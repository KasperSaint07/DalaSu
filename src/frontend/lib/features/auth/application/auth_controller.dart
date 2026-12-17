import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_failure.dart';
import '../../../core/network/session_token.dart';
import '../data/auth_repository.dart';
import '../data/token_store.dart';

enum AuthStatus { restoring, signedOut, signedIn, recovery }

enum AuthError {
  credentials,
  emailExists,
  validation,
  connection,
  storage,
  unknown,
  registered,
}

class AuthController extends ChangeNotifier {
  AuthController(this.repository, this.store, this.token) {
    token.onUnauthorized = () {
      unawaited(logout());
    };
  }
  final AuthRepository repository;
  final TokenStore store;
  final SessionToken token;
  AuthStatus status = AuthStatus.restoring;
  Account? account;
  AuthError? error;
  bool busy = false;
  bool _disposed = false;
  int _generation = 0;
  Future<void> _storageQueue = Future.value();

  Future<void> _persist(Future<void> Function() action) {
    final next = _storageQueue.then((_) => action());
    _storageQueue = next.catchError((Object _) {});
    return next;
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  bool _current(int generation) => !_disposed && generation == _generation;

  Future<void> restore() async {
    if (busy) return;
    final generation = ++_generation;
    busy = true;
    status = AuthStatus.restoring;
    error = null;
    _notify();
    try {
      final saved = await store.read();
      if (!_current(generation)) return;
      if (saved == null || saved.isEmpty) {
        status = AuthStatus.signedOut;
      } else {
        token.value = saved;
        final user = await repository.me();
        if (!_current(generation)) return;
        account = user;
        status = AuthStatus.signedIn;
      }
    } catch (e) {
      if (!_current(generation)) return;
      token.value = null;
      status = AuthStatus.recovery;
      error = e is ApiFailure ? _error(e) : AuthError.storage;
    } finally {
      if (_current(generation)) {
        busy = false;
        _notify();
      }
    }
  }

  Future<void> submit({
    required String email,
    required String password,
    String? name,
    String language = 'ru',
  }) async {
    if (busy || status == AuthStatus.recovery) return;
    final generation = ++_generation;
    busy = true;
    error = null;
    bool registered = false;
    _notify();
    try {
      if (name != null) {
        await repository.register(name, email, password, language);
        registered = true;
      }
      if (!_current(generation)) return;
      final accessToken = await repository.login(email, password);
      if (!_current(generation)) return;
      token.value = accessToken;
      final user = await repository.me();
      if (!_current(generation)) return;
      try {
        await _persist(() => store.write(accessToken));
      } catch (_) {
        throw const _StorageFailure();
      }
      if (!_current(generation)) return;
      account = user;
      status = AuthStatus.signedIn;
    } catch (e) {
      if (!_current(generation)) return;
      token.value = null;
      account = null;
      error = e is _StorageFailure
          ? AuthError.storage
          : registered
          ? AuthError.registered
          : _error(e);
      status = e is _StorageFailure
          ? AuthStatus.recovery
          : AuthStatus.signedOut;
    } finally {
      if (_current(generation)) {
        busy = false;
        _notify();
      }
    }
  }

  Future<void> logout() async {
    final generation = ++_generation;
    token.value = null;
    account = null;
    busy = true;
    status = AuthStatus.restoring;
    error = null;
    _notify();
    try {
      await _persist(store.delete);
      if (_current(generation)) status = AuthStatus.signedOut;
    } catch (_) {
      if (_current(generation)) {
        status = AuthStatus.recovery;
        error = AuthError.storage;
      }
    } finally {
      if (_current(generation)) {
        busy = false;
        _notify();
      }
    }
  }

  AuthError _error(Object error) {
    if (error is _StorageFailure) return AuthError.storage;
    if (error is ApiFailure) {
      if (error.statusCode == 401) return AuthError.credentials;
      if (error.code == 'EMAIL_EXISTS') return AuthError.emailExists;
      if (error.statusCode == 422) return AuthError.validation;
      if (error.kind == FailureKind.network ||
          error.kind == FailureKind.timeout) {
        return AuthError.connection;
      }
    }
    return AuthError.unknown;
  }

  @override
  void dispose() {
    _disposed = true;
    _generation++;
    token.onUnauthorized = null;
    super.dispose();
  }
}

class _StorageFailure implements Exception {
  const _StorageFailure();
}

final authControllerProvider = Provider<AuthController>((ref) {
  final controller = AuthController(
    ref.watch(authRepositoryProvider),
    ref.watch(tokenStoreProvider),
    ref.watch(sessionTokenProvider),
  );
  ref.onDispose(controller.dispose);
  unawaited(controller.restore());
  return controller;
});

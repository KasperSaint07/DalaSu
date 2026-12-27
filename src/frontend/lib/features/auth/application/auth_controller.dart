import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_failure.dart';
import '../../../core/config/app_config.dart';
import '../../../core/config/profile_store.dart';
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

typedef AuthConnection = ({
  AuthRepository repository,
  TokenStore store,
  SessionToken token,
});

class AuthController extends ChangeNotifier {
  AuthController(
    this.repository,
    this.store,
    this.token, {
    this.profileStore,
    this.profiles = const [],
    this.replaceConnection,
  }) {
    _bindUnauthorized();
  }
  AuthRepository repository;
  TokenStore store;
  SessionToken token;
  final ProfileStore? profileStore;
  final List<ConnectionProfile> profiles;
  final AuthConnection Function(AppConfig)? replaceConnection;
  ConnectionProfile? selectedProfile;
  bool switching = false;
  bool profileLoading = false;
  bool _profileLoadFailed = false;
  ConnectionProfile? _pendingProfile;
  Future<void>? _initialization;
  int connectionRevision = 0;

  void _bindUnauthorized() {
    final boundToken = token;
    boundToken.onUnauthorized = () {
      if (!_disposed && identical(token, boundToken) && !switching) {
        unawaited(logout());
      }
    };
  }

  void _replace(AppConfig config) {
    final next = replaceConnection!(config);
    repository = next.repository;
    store = next.store;
    token = next.token;
    _bindUnauthorized();
  }

  Future<void> initialize() => _initialization ??= _initialize();

  Future<void> _initialize() async {
    if (profileLoading) return;
    if (profiles.isEmpty) return restore();
    profileLoading = true;
    busy = true;
    status = AuthStatus.restoring;
    error = null;
    _notify();
    try {
      final id = kDebugMode ? await profileStore?.read() : null;
      if (_disposed) return;
      final selected = profiles.firstWhere(
        (p) => p.id == id,
        orElse: () => profiles.first,
      );
      _profileLoadFailed = false;
      profileLoading = false;
      await switchProfile(selected, persist: false);
    } catch (_) {
      if (_disposed) return;
      _profileLoadFailed = true;
      busy = false;
      status = AuthStatus.recovery;
      error = AuthError.storage;
    } finally {
      profileLoading = false;
      _notify();
    }
  }

  Future<void> switchProfile(
    ConnectionProfile profile, {
    bool persist = true,
  }) async {
    if (_disposed || switching || profileLoading || replaceConnection == null) {
      return;
    }
    if (!profiles.contains(profile) || (!kDebugMode && persist)) return;
    // Retire credentials and callbacks BEFORE cancelling/closing the old transport.
    final generation = ++_generation;
    token.value = null;
    account = null;
    token.onUnauthorized = null;
    switching = true;
    busy = true;
    error = null;
    status = AuthStatus.restoring;
    if (persist) connectionRevision++;
    final previous = selectedProfile ?? profiles.first;
    repository.client.close();
    _notify();
    try {
      if (persist) await profileStore?.write(profile.id);
      if (!_current(generation)) return;
      _replace(profile.config);
      selectedProfile = profile;
      _profileLoadFailed = false;
      _pendingProfile = null;
    } catch (_) {
      if (!_current(generation)) return;
      // The previous client was retired; rebuild it even if persistence failed.
      _replace(previous.config);
      selectedProfile = previous;
      _pendingProfile = profile;
      status = AuthStatus.recovery;
      error = AuthError.storage;
    } finally {
      if (_current(generation)) {
        switching = false;
        // Keep busy=true when handing straight off to restore() so listeners
        // never observe (status: restoring, busy: false, error: null).
        if (error != null) busy = false;
        _notify();
      }
    }
    if (_current(generation) && error == null) {
      await restore(fromSwitch: true);
    }
  }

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

  bool get canRetry =>
      error != AuthError.storage ||
      _profileLoadFailed ||
      _pendingProfile != null;
  bool get canLogout => !switching && !profileLoading && !_profileLoadFailed;

  bool _current(int generation) => !_disposed && generation == _generation;

  Future<void> restore({bool fromSwitch = false}) async {
    if (_disposed) return;
    if (_pendingProfile != null) return switchProfile(_pendingProfile!);
    if (_profileLoadFailed) {
      _initialization = null;
      return initialize();
    }
    if (busy && !fromSwitch) return;
    final generation = ++_generation;
    busy = true;
    status = AuthStatus.restoring;
    error = null;
    _notify();
    try {
      await _storageQueue;
      if (!_current(generation)) return;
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
      final cancelled = e is ApiFailure && e.kind == FailureKind.cancelled;
      status = cancelled ? AuthStatus.signedOut : AuthStatus.recovery;
      error = cancelled
          ? null
          : e is ApiFailure
          ? _error(e)
          : AuthError.storage;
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
    final operationStore = store;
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
        await _persist(() async {
          if (_current(generation)) await operationStore.write(accessToken);
        });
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
    if (switching || profileLoading || _profileLoadFailed) return;
    _pendingProfile = null;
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
    token.value = null;
    account = null;
    token.onUnauthorized = null;
    super.dispose();
  }
}

class _StorageFailure implements Exception {
  const _StorageFailure();
}

// This provider intentionally READS dependencies: the controller and router stay
// alive across config changes. Only switchProfile replaces the connection bundle.
final authControllerProvider = Provider<AuthController>((ref) {
  final controller = AuthController(
    ref.read(authRepositoryProvider),
    ref.read(tokenStoreProvider),
    ref.read(sessionTokenProvider),
    profileStore: ref.read(profileStoreProvider),
    profiles: connectionProfiles(),
    replaceConnection: (config) {
      ref.read(activeConfigProvider.notifier).select(config);
      // Explicitly rebuild transport dependencies even if AppConfig gains value equality.
      ref.invalidate(sessionTokenProvider);
      ref.invalidate(tokenStoreProvider);
      ref.invalidate(apiClientProvider);
      ref.invalidate(authRepositoryProvider);
      return (
        repository: ref.read(authRepositoryProvider),
        store: ref.read(tokenStoreProvider),
        token: ref.read(sessionTokenProvider),
      );
    },
  );
  ref.onDispose(controller.dispose);
  // In profile/release there is no async storage read to yield during bootstrap.
  // Defer config publication until this provider has finished construction.
  unawaited(Future<void>.microtask(controller.initialize));
  return controller;
});

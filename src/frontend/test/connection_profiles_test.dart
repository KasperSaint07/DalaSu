import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:dalasu/app/app.dart';
import 'package:dalasu/app/router/app_router.dart';
import 'package:dalasu/core/config/app_config.dart';
import 'package:dalasu/core/config/profile_store.dart';
import 'package:dalasu/core/network/api_client.dart';
import 'package:dalasu/core/network/api_failure.dart';
import 'package:dalasu/core/network/session_token.dart';
import 'package:dalasu/features/auth/application/auth_controller.dart';
import 'package:dalasu/features/auth/data/auth_repository.dart';
import 'package:dalasu/features/auth/data/token_store.dart';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'support/auth_fakes.dart';

class MemoryProfileStore implements ProfileStore {
  String? value;
  bool failRead = false;
  bool failWrite = false;
  Completer<String?>? pending;
  Completer<void>? pendingWrite;
  @override
  Future<String?> read() async {
    if (failRead) throw StateError('read');
    return pending == null ? value : pending!.future;
  }

  @override
  Future<void> write(String id) async {
    if (failWrite) throw StateError('write');
    if (pendingWrite != null) await pendingWrite!.future;
    value = id;
  }
}

class DelayedAdapter implements HttpClientAdapter {
  final started = Completer<void>();
  final response = Completer<ResponseBody>();
  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? stream,
    Future<void>? cancelFuture,
  ) {
    started.complete();
    return response.future;
  }

  // Deliberately deliver responses even after close to exercise lifecycle guards.
  @override
  void close({bool force = false}) {}
}

final profiles = [
  ConnectionProfile('emulator', AppConfig('http://10.0.2.2:8000')),
  ConnectionProfile('usb', AppConfig('http://127.0.0.1:8000')),
];

class Harness {
  final storage = MemoryProfileStore();
  final stores = [MemoryTokenStore(), MemoryTokenStore()];
  final repositories = [FakeAuthRepository(), FakeAuthRepository()];
  late final AuthController auth = AuthController(
    repositories[0],
    stores[0],
    SessionToken(),
    profileStore: storage,
    profiles: profiles,
    replaceConnection: (config) {
      final i = profiles.indexWhere((p) => p.config.origin == config.origin);
      return (
        repository: repositories[i],
        store: stores[i],
        token: SessionToken(),
      );
    },
  );
  void dispose() {
    auth.dispose();
    for (final repo in repositories) {
      repo.client.close();
    }
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('switch interrupts login, blocks overlapping switches and ignores late login', () async {
    final h = Harness();
    addTearDown(h.dispose);
    await h.auth.initialize();
    final response = Completer<String>();
    h.repositories[0].onLogin = () => response.future;
    final login = h.auth.submit(
      email: 'test@example.com',
      password: 'test-password',
    );
    h.storage.pendingWrite = Completer<void>();
    final switching = h.auth.switchProfile(profiles[1]);
    expect(h.auth.token.value, isNull);
    expect(h.auth.account, isNull);
    await h.auth.switchProfile(profiles[0]);
    h.storage.pendingWrite!.complete();
    await switching;
    response.complete('old-login-token');
    await login;
    expect(h.auth.selectedProfile, profiles[1]);
    expect(h.storage.value, 'usb');
    expect(h.stores[0].value, isNull);
    expect(h.stores[1].value, isNull);
    expect(h.auth.status, AuthStatus.signedOut);
  });

  test(
    'profile resolves before first restore and survives controller restart',
    () async {
      final h = Harness();
      addTearDown(h.dispose);
      h.storage.pending = Completer<String?>();
      h.stores[1].value = 'usb-token';
      var calls = 0;
      h.repositories[1].onMe = () async {
        calls++;
        return const Account(id: '2', name: 'USB', email: 'usb@example.com');
      };
      final startup = h.auth.initialize();
      expect(calls, 0);
      expect(h.auth.token.value, isNull);
      h.storage.pending!.complete('usb');
      await startup;
      expect(calls, 1);
      expect(h.auth.token.value, 'usb-token');
      await h.auth.switchProfile(profiles[0]);
      expect(h.storage.value, 'emulator');
      final next = Harness();
      addTearDown(next.dispose);
      next.storage.value = h.storage.value;
      await next.auth.initialize();
      expect(next.auth.selectedProfile!.id, 'emulator');
    },
  );

  test(
    'secure profile key is separate and origin tokens are isolated',
    () async {
      FlutterSecureStorage.setMockInitialValues({});
      final a = SecureTokenStore(profiles[0].config.origin.toString());
      final b = SecureTokenStore(profiles[1].config.origin.toString());
      final selection = SecureProfileStore();
      await a.write('a');
      await b.write('b');
      await selection.write('usb');
      await a.delete();
      expect(await a.read(), isNull);
      expect(await b.read(), 'b');
      expect(await selection.read(), 'usb');
    },
  );

  test('profile read and write failures can be retried', () async {
    final h = Harness();
    addTearDown(h.dispose);
    h.stores[0].value = 'default-origin-token';
    h.storage.failRead = true;
    await h.auth.initialize();
    expect(h.auth.status, AuthStatus.recovery);
    expect(h.auth.busy, isFalse);
    expect(h.auth.canRetry, isTrue);
    expect(h.auth.canLogout, isFalse);
    // Logout while profile load failed must not delete the default origin token.
    await h.auth.logout();
    expect(h.stores[0].value, 'default-origin-token');
    expect(h.auth.status, AuthStatus.recovery);
    h.storage.failRead = false;
    await h.auth.restore();
    expect(h.auth.status, AuthStatus.signedIn);
    h.storage.failWrite = true;
    await h.auth.switchProfile(profiles[1]);
    expect(h.auth.error, AuthError.storage);
    expect(h.auth.canRetry, isTrue);
    expect(h.auth.canLogout, isTrue);
    h.storage.failWrite = false;
    await h.auth.restore();
    expect(h.auth.selectedProfile!.id, 'usb');
    expect(h.storage.value, 'usb');
    expect(h.auth.status, AuthStatus.signedOut);
  });

  test('logout after failed profile write clears pending switch', () async {
    final h = Harness();
    addTearDown(h.dispose);
    await h.auth.initialize();
    h.stores[0].value = 'emu-token';
    h.storage.failWrite = true;
    await h.auth.switchProfile(profiles[1]);
    expect(h.auth.status, AuthStatus.recovery);
    await h.auth.logout();
    expect(h.stores[0].value, isNull);
    expect(h.auth.status, AuthStatus.signedOut);
    h.storage.failWrite = false;
    await h.auth.restore();
    expect(h.auth.selectedProfile!.id, 'emulator');
    expect(h.auth.status, AuthStatus.signedOut);
  });

  test('token write failure hides retry and keeps logout available', () async {
    final h = Harness();
    addTearDown(h.dispose);
    await h.auth.initialize();
    h.stores[0].fail = true;
    await h.auth.submit(email: 'a@b.kz', password: 'long-password');
    expect(h.auth.status, AuthStatus.recovery);
    expect(h.auth.error, AuthError.storage);
    expect(h.auth.canRetry, isFalse);
    expect(h.auth.canLogout, isTrue);
  });

  test('retry after profile read and write failures keeps pending choice', () async {
    final h = Harness();
    addTearDown(h.dispose);
    h.storage.failRead = true;
    await h.auth.initialize();
    expect(h.auth.status, AuthStatus.recovery);
    h.storage.failWrite = true;
    await h.auth.switchProfile(profiles[1]);
    expect(h.auth.status, AuthStatus.recovery);
    h.storage.failRead = false;
    h.storage.failWrite = false;
    await h.auth.restore();
    expect(h.auth.selectedProfile!.id, 'usb');
    expect(h.storage.value, 'usb');
    expect(h.auth.status, AuthStatus.signedOut);
  });

  test('switchProfile never notifies (restoring, busy: false, error: null)', () async {
    final h = Harness();
    addTearDown(h.dispose);
    await h.auth.initialize();
    var invalidStateSeen = false;
    h.auth.addListener(() {
      if (h.auth.status == AuthStatus.restoring &&
          !h.auth.busy &&
          h.auth.error == null) {
        invalidStateSeen = true;
      }
    });
    await h.auth.switchProfile(profiles[1]);
    expect(invalidStateSeen, isFalse);
    expect(h.auth.status, AuthStatus.signedOut);
    expect(h.auth.busy, isFalse);
  });

  test('cancelled current restore moves to signedOut without recovery error', () async {
    final h = Harness();
    addTearDown(h.dispose);
    await h.auth.initialize();
    h.stores[0].value = 'saved';
    h.repositories[0].onMe = () async {
      throw const ApiFailure(FailureKind.cancelled);
    };
    await h.auth.restore();
    expect(h.auth.status, AuthStatus.signedOut);
    expect(h.auth.error, isNull);
    expect(h.auth.token.value, isNull);
    expect(h.auth.busy, isFalse);
  });

  for (final result in ['cancel', 'success']) {
    test('late $result from old restore cannot replace new session', () async {
      final h = Harness();
      addTearDown(h.dispose);
      final old = Completer<Account>();
      h.stores[0].value = 'same-token';
      h.stores[1].value = 'same-token';
      h.repositories[0].onMe = () => old.future;
      final startup = h.auth.initialize();
      await Future<void>.delayed(Duration.zero);
      await h.auth.switchProfile(profiles[1]);
      final current = h.auth.account;
      if (result == 'cancel') {
        old.completeError(const ApiFailure(FailureKind.cancelled));
      } else {
        old.complete(
          const Account(id: 'old', name: 'Old', email: 'old@example.com'),
        );
      }
      await startup;
      expect(h.auth.account, same(current));
      expect(h.auth.status, AuthStatus.signedIn);
      expect(h.auth.error, isNull);
    });
  }

  test(
    'real Dio late 401 cannot delete new origin with identical token text',
    () async {
      final adapter = DelayedAdapter();
      final oldToken = SessionToken()..value = 'same-token';
      final oldStore = MemoryTokenStore()..value = 'same-token';
      final newStore = MemoryTokenStore()..value = 'same-token';
      final client = ApiClient(
        config: profiles[0].config,
        dio: Dio()..httpClientAdapter = adapter,
        accessToken: () => oldToken.value,
        onUnauthorized: () => oldToken.onUnauthorized?.call(),
      );
      final next = FakeAuthRepository();
      final auth = AuthController(
        AuthRepository(client),
        oldStore,
        oldToken,
        profiles: profiles,
        profileStore: MemoryProfileStore(),
        replaceConnection: (_) =>
            (repository: next, store: newStore, token: SessionToken()),
      );
      addTearDown(() {
        auth.dispose();
        client.close();
        next.client.close();
      });
      final restore = auth.restore();
      await adapter.started.future;
      await auth.switchProfile(profiles[1]);
      // Even if credentials are accidentally reused, the retired transport is inert.
      oldToken.value = 'same-token';
      adapter.response.complete(
        ResponseBody.fromString(
          jsonEncode({
            'error': {'code': 'UNAUTHORIZED'},
          }),
          401,
          headers: {
            Headers.contentTypeHeader: ['application/json'],
          },
        ),
      );
      await restore;
      expect(auth.status, AuthStatus.signedIn);
      expect(newStore.value, 'same-token');
      expect(oldStore.value, 'same-token');
    },
  );

  test(
    'profile/release catalog ignores LAN and keeps fixed configured origin',
    () {
      final fixed = profilesForEnvironment(
        debug: false,
        web: false,
        android: true,
        configured: 'https://api.example.com',
        lan: 'http://192.168.1.1:8000',
      );
      expect(fixed.map((p) => p.id), ['configured']);
      expect(fixed.single.config.origin.toString(), 'https://api.example.com');
      expect(
        profilesForEnvironment(
          debug: false,
          web: false,
          android: true,
        ).single.config.origin,
        Uri.parse('http://10.0.2.2:8000'),
      );
      final webProfiles = profilesForEnvironment(
        debug: true,
        web: true,
        android: false,
      );
      expect(webProfiles.map((p) => p.id), ['configured']);
      expect(webProfiles.first.config.origin, Uri.parse('http://localhost:8000'));
      expect(
        () => profilesForEnvironment(
          debug: true,
          web: false,
          android: true,
          lan: 'http://192.168.1.1:8000/api/v1',
        ),
        throwsA(
          isA<ArgumentError>().having(
            (e) => e.message,
            'message',
            contains('DEV_LAN_API_BASE_URL'),
          ),
        ),
      );
    },
  );

  testWidgets(
    'provider controller/router stable; switcher on login and recovery; manual switch resets route',
    (tester) async {
      FlutterSecureStorage.setMockInitialValues({});
      final profileStore = MemoryProfileStore();
      final container = ProviderContainer(
        overrides: [profileStoreProvider.overrideWithValue(profileStore)],
      );
      addTearDown(container.dispose);
      final auth = container.read(authControllerProvider);
      final router = container.read(routerProvider);
      router.go('/register');
      await auth.initialize();
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const DalaSuApp(),
        ),
      );
      await tester.pumpAndSettle();
      expect(router.routeInformationProvider.value.uri.path, '/register');
      expect(find.byKey(const ValueKey('connection-profile')), findsOneWidget);
      final usb = auth.profiles.firstWhere((p) => p.id == 'usb');
      await auth.switchProfile(usb);
      await tester.pumpAndSettle();
      expect(container.read(authControllerProvider), same(auth));
      expect(container.read(routerProvider), same(router));
      expect(router.routeInformationProvider.value.uri.path, '/login');
      profileStore.failWrite = true;
      await auth.switchProfile(auth.profiles.first);
      await tester.pumpAndSettle();
      expect(router.routeInformationProvider.value.uri.path, '/session');
      expect(find.byKey(const ValueKey('connection-profile')), findsOneWidget);
      expect(find.text('Повторить'), findsOneWidget);
      profileStore.failWrite = false;
      await tester.tap(find.text('Повторить'));
      await tester.pumpAndSettle();
      expect(router.routeInformationProvider.value.uri.path, '/login');
      // Re-selecting the already active profile must not trigger another switch.
      final revBefore = auth.connectionRevision;
      final dropdown = find.byKey(const ValueKey('connection-profile'));
      await tester.ensureVisible(dropdown);
      await tester.pumpAndSettle();
      await tester.tap(dropdown);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Эмулятор').last);
      await tester.pumpAndSettle();
      expect(auth.connectionRevision, revBefore);
      expect(tester.takeException(), isNull);
    },
  );
}

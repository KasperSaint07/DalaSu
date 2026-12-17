import 'dart:async';

import 'package:dalasu/core/network/api_failure.dart';
import 'package:dalasu/core/network/session_token.dart';
import 'package:dalasu/features/auth/application/auth_controller.dart';
import 'package:dalasu/features/auth/data/auth_repository.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/auth_fakes.dart';

void main() {
  late FakeAuthRepository repository;
  late MemoryTokenStore store;
  late SessionToken token;
  late AuthController controller;
  setUp(() {
    repository = FakeAuthRepository();
    store = MemoryTokenStore();
    token = SessionToken();
    controller = AuthController(repository, store, token);
  });
  tearDown(() {
    controller.dispose();
    repository.client.close();
  });
  test('register, login, persist, restore and logout', () async {
    await controller.restore();
    expect(controller.status, AuthStatus.signedOut);
    await controller.submit(
      email: 'farmer@example.com',
      password: 'long-password',
      name: 'Алия',
    );
    expect(repository.registrations, 1);
    expect(repository.logins, 1);
    expect(controller.account!.id, '1');
    expect(store.value, 'test-token');
    final restored = AuthController(repository, store, token);
    await restored.restore();
    expect(restored.status, AuthStatus.signedIn);
    await restored.logout();
    expect(store.value, isNull);
    expect(token.value, isNull);
    expect(restored.status, AuthStatus.signedOut);
    restored.dispose();
  });
  test('network failure preserves stored token and allows retry', () async {
    store.value = 'saved';
    repository.failure = const ApiFailure(FailureKind.network);
    await controller.restore();
    expect(controller.status, AuthStatus.recovery);
    expect(store.value, 'saved');
    expect(token.value, isNull);
    repository.failure = null;
    await controller.restore();
    expect(controller.status, AuthStatus.signedIn);
  });
  test('late response cannot restore a logged out session', () async {
    final pending = Completer<Account>();
    repository.onMe = () => pending.future;
    final login = controller.submit(email: 'a@b.kz', password: 'long-password');
    await Future<void>.delayed(Duration.zero);
    await controller.logout();
    pending.complete(const Account(id: '1', name: 'User', email: 'a@b.kz'));
    await login;
    expect(controller.status, AuthStatus.signedOut);
    expect(store.value, isNull);
    expect(token.value, isNull);
  });
  test('registration success followed by login failure is explicit', () async {
    repository.failure = const ApiFailure(FailureKind.network);
    await controller.submit(
      email: 'a@b.kz',
      password: 'long-password',
      name: 'Name',
    );
    expect(controller.error, AuthError.registered);
    expect(store.value, isNull);
  });
  test('duplicate submission is ignored', () async {
    final pending = Completer<Account>();
    repository.onMe = () => pending.future;
    final first = controller.submit(email: 'a@b.kz', password: 'long-password');
    await controller.submit(email: 'a@b.kz', password: 'long-password');
    pending.complete(const Account(id: '1', name: 'User', email: 'a@b.kz'));
    await first;
    expect(repository.logins, 1);
  });
  test('failed deletion locks navigation until successful retry', () async {
    store.value = 'saved';
    store.fail = true;
    await controller.logout();
    expect(controller.status, AuthStatus.recovery);
    expect(controller.error, AuthError.storage);
    expect(token.value, isNull);
    store.fail = false;
    await controller.logout();
    expect(store.value, isNull);
    expect(controller.status, AuthStatus.signedOut);
  });
  test('failed write enters recovery and can be cleared', () async {
    store.fail = true;
    await controller.submit(email: 'a@b.kz', password: 'long-password');
    expect(controller.status, AuthStatus.recovery);
    expect(controller.error, AuthError.storage);
    expect(token.value, isNull);
    store.fail = false;
    await controller.logout();
    expect(store.value, isNull);
    expect(controller.status, AuthStatus.signedOut);
  });
  test('unauthorized hook clears persisted session', () async {
    store.value = 'expired';
    token.value = 'expired';
    token.onUnauthorized!();
    await Future<void>.delayed(Duration.zero);
    expect(store.value, isNull);
    expect(controller.status, AuthStatus.signedOut);
  });
}

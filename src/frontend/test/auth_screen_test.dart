import 'package:dalasu/app/app.dart';
import 'package:dalasu/app/router/app_router.dart';
import 'package:dalasu/core/network/api_failure.dart';
import 'package:dalasu/core/network/session_token.dart';
import 'package:dalasu/features/auth/application/auth_controller.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'support/auth_fakes.dart';

void main() {
  testWidgets(
    'registration validates, signs in, logs out and guards back navigation',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final store = MemoryTokenStore();
      final repository = FakeAuthRepository();
      final auth = AuthController(repository, store, SessionToken());
      await auth.restore();
      final container = ProviderContainer(
        overrides: [authControllerProvider.overrideWithValue(auth)],
      );
      addTearDown(() {
        container.dispose();
        auth.dispose();
        repository.client.close();
      });
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const DalaSuApp(),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Вход в DalaSu'), findsOneWidget);
      await tester.tap(find.text('Нет аккаунта? Зарегистрироваться'));
      await tester.pumpAndSettle();
      await tester.ensureVisible(find.text('Создать аккаунт'));
      await tester.tap(find.text('Создать аккаунт'));
      await tester.pumpAndSettle();
      expect(repository.registrations, 0);
      final fields = find.byType(TextFormField);
      await tester.enterText(fields.at(0), 'Алия');
      await tester.enterText(fields.at(1), 'farmer@example.com');
      await tester.enterText(fields.at(2), 'long-password');
      await tester.enterText(fields.at(3), 'different');
      await tester.ensureVisible(find.text('Создать аккаунт'));
      await tester.tap(find.text('Создать аккаунт'));
      await tester.pumpAndSettle();
      expect(find.text('Пароли не совпадают'), findsOneWidget);
      await tester.enterText(fields.at(3), 'long-password');
      await tester.ensureVisible(find.text('Создать аккаунт'));
      await tester.tap(find.text('Создать аккаунт'));
      await tester.pumpAndSettle();
      expect(store.value, 'test-token');
      expect(find.text('Вода с заботой о поле'), findsOneWidget);
      container.read(routerProvider).go('/settings');
      await tester.pumpAndSettle();
      await tester.tap(find.text('Выйти из аккаунта'));
      await tester.pumpAndSettle();
      expect(find.text('Вход в DalaSu'), findsOneWidget);
      expect(store.value, isNull);
      container.read(routerProvider).go('/settings');
      await tester.pumpAndSettle();
      expect(find.text('Вход в DalaSu'), findsOneWidget);
      await tester.binding.handlePopRoute();
      await tester.pumpAndSettle();
      expect(find.text('Вход в DalaSu'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
  testWidgets(
    'invalid credentials stay on login and Kazakh layout fits small screen',
    (tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final repository = FakeAuthRepository()
        ..failure = const ApiFailure(FailureKind.server, statusCode: 401);
      final auth = AuthController(
        repository,
        MemoryTokenStore(),
        SessionToken(),
      );
      await auth.restore();
      final container = ProviderContainer(
        overrides: [authControllerProvider.overrideWithValue(auth)],
      );
      addTearDown(() {
        container.dispose();
        auth.dispose();
        repository.client.close();
      });
      await tester.pumpWidget(
        UncontrolledProviderScope(
          container: container,
          child: const DalaSuApp(),
        ),
      );
      await tester.pumpAndSettle();
      await tester.enterText(
        find.byType(TextFormField).at(0),
        'farmer@example.com',
      );
      await tester.enterText(find.byType(TextFormField).at(1), 'wrong');
      await tester.tap(find.text('Войти'));
      await tester.pumpAndSettle();
      expect(find.text('Неверный email или пароль'), findsOneWidget);
      await tester.tap(find.text('Русский'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Қазақша').last);
      await tester.pumpAndSettle();
      expect(find.text('DalaSu жүйесіне кіру'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}

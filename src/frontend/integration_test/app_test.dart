import 'package:dalasu/app/app.dart';
import 'package:dalasu/features/auth/data/token_store.dart';
import 'package:dalasu/core/config/app_config.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('real API: registration, persistent session, logout and login', (
    tester,
  ) async {
    final email = 'dal54-${DateTime.now().microsecondsSinceEpoch}@example.com';
    const password = 'DAL54-test-password-123';
    var container = ProviderContainer();
    final origin = container.read(appConfigProvider).origin.toString();
    final store = SecureTokenStore(origin);
    await store.delete();
    addTearDown(() async {
      await store.delete();
      container.dispose();
    });
    Future<void> settleUntil(Finder finder) async {
      for (var i = 0; i < 150; i++) {
        await tester.pump(const Duration(milliseconds: 200));
        if (finder.evaluate().isNotEmpty) return;
      }
      expect(finder, findsWidgets);
    }

    await tester.pumpWidget(
      UncontrolledProviderScope(container: container, child: const DalaSuApp()),
    );
    await settleUntil(find.text('Вход в DalaSu'));
    await tester.tap(find.text('Нет аккаунта? Зарегистрироваться'));
    await tester.pumpAndSettle();
    var fields = find.byType(TextFormField);
    await tester.enterText(fields.at(0), 'DAL-54 test');
    await tester.enterText(fields.at(1), email);
    await tester.enterText(fields.at(2), password);
    await tester.enterText(fields.at(3), password);
    await tester.ensureVisible(find.text('Создать аккаунт'));
    await tester.tap(find.text('Создать аккаунт'));
    await settleUntil(find.text('Вода с заботой о поле'));
    expect(await store.read(), isNotEmpty);
    // Recreate the provider tree: restore must read actual platform storage and call /users/me.
    await tester.pumpWidget(const SizedBox.shrink());
    container.dispose();
    container = ProviderContainer();
    await tester.pumpWidget(
      UncontrolledProviderScope(container: container, child: const DalaSuApp()),
    );
    await settleUntil(find.text('Вода с заботой о поле'));
    await tester.tap(find.text('Настройки').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Выйти из аккаунта'));
    await settleUntil(find.text('Вход в DalaSu'));
    expect(await store.read(), isNull);
    fields = find.byType(TextFormField);
    await tester.enterText(fields.at(0), email);
    await tester.enterText(fields.at(1), password);
    await tester.tap(find.text('Войти'));
    await settleUntil(find.text('Вода с заботой о поле'));
  });
}

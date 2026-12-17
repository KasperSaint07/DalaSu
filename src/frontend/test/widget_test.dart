import 'package:dalasu/features/auth/application/auth_controller.dart';

import 'support/auth_fakes.dart';

import 'package:dalasu/app/app.dart';
import 'package:dalasu/app/router/app_router.dart';
import 'package:dalasu/core/network/api_failure.dart';
import 'package:dalasu/features/settings/presentation/preferences.dart';
import 'package:dalasu/features/system_status/data/health_repository.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  testWidgets('mobile navigation, locale, theme and Android back', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final container = ProviderContainer(
      overrides: [
        authControllerProvider.overrideWith((ref) {
          final c = signedInController();
          ref.onDispose(c.dispose);
          return c;
        }),
      ],
    );
    addTearDown(container.dispose);
    await tester.pumpWidget(
      UncontrolledProviderScope(container: container, child: const DalaSuApp()),
    );
    await tester.pumpAndSettle();
    expect(find.text('Вода с заботой о поле'), findsOneWidget);
    expect(find.byType(NavigationBar), findsOneWidget);
    await tester.tap(
      find.descendant(
        of: find.byType(NavigationBar),
        matching: find.text('Настройки'),
      ),
    );
    await tester.pumpAndSettle();
    expect(
      container.read(routerProvider).routeInformationProvider.value.uri.path,
      '/settings',
    );
    await tester.tap(find.text('Русский'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Қазақша').last);
    await tester.pumpAndSettle();
    expect(find.text('Интерфейс тілі'), findsOneWidget);
    container.read(preferencesProvider.notifier).setTheme(ThemeMode.dark);
    await tester.pumpAndSettle();
    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).themeMode,
      ThemeMode.dark,
    );
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('Егістікке қамқорлық, суға үнем'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('wide layout and unknown route recover to home', (tester) async {
    tester.view.physicalSize = const Size(1280, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final container = ProviderContainer(
      overrides: [
        authControllerProvider.overrideWith((ref) {
          final c = signedInController();
          ref.onDispose(c.dispose);
          return c;
        }),
      ],
    );
    addTearDown(container.dispose);
    await tester.pumpWidget(
      UncontrolledProviderScope(container: container, child: const DalaSuApp()),
    );
    await tester.pumpAndSettle();
    expect(find.byType(NavigationRail), findsOneWidget);
    container.read(routerProvider).go('/missing');
    await tester.pumpAndSettle();
    expect(find.text('Страница не найдена'), findsOneWidget);
    await tester.tap(find.text('На главную'));
    await tester.pumpAndSettle();
    expect(find.text('Вода с заботой о поле'), findsOneWidget);
  });

  testWidgets('health failure can be retried successfully', (tester) async {
    var attempts = 0;
    final container = ProviderContainer(
      overrides: [
        authControllerProvider.overrideWith((ref) {
          final c = signedInController();
          ref.onDispose(c.dispose);
          return c;
        }),
        healthCheckProvider.overrideWith((ref) async {
          if (++attempts == 1) throw const ApiFailure(FailureKind.network);
        }),
      ],
    );
    addTearDown(container.dispose);
    await tester.pumpWidget(
      UncontrolledProviderScope(container: container, child: const DalaSuApp()),
    );
    container.read(routerProvider).go('/system-status');
    await tester.pumpAndSettle();
    expect(find.text('Не удалось подключиться'), findsOneWidget);
    await tester.tap(find.text('Проверить снова'));
    await tester.pumpAndSettle();
    expect(find.text('Сервер доступен'), findsOneWidget);
    expect(attempts, 2);
  });
}

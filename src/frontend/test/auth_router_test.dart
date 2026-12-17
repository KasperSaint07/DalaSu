import 'package:dalasu/app/app.dart';
import 'package:dalasu/app/router/app_router.dart';
import 'package:dalasu/core/network/session_token.dart';
import 'package:dalasu/features/auth/application/auth_controller.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/auth_fakes.dart';

void main() {
  for (final authenticated in [false, true]) {
    testWidgets(
      'startup preserves ${authenticated ? 'settings' : 'registration'} route',
      (tester) async {
        final repository = FakeAuthRepository();
        final store = MemoryTokenStore();
        if (authenticated) store.value = 'saved';
        final auth = AuthController(repository, store, SessionToken());
        final container = ProviderContainer(
          overrides: [authControllerProvider.overrideWithValue(auth)],
        );
        addTearDown(() {
          container.dispose();
          auth.dispose();
          repository.client.close();
        });
        final router = container.read(routerProvider);
        router.go(authenticated ? '/settings' : '/register');
        await tester.pumpWidget(
          UncontrolledProviderScope(
            container: container,
            child: const DalaSuApp(),
          ),
        );
        await tester.pump();
        await auth.restore();
        await tester.pumpAndSettle();
        expect(
          router.routeInformationProvider.value.uri.path,
          authenticated ? '/settings' : '/register',
        );
      },
    );
  }
}

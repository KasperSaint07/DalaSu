import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../features/home/presentation/home_screen.dart';
import '../../features/settings/presentation/settings_screen.dart';
import '../../features/system_status/presentation/system_status_screen.dart';
import '../../l10n/app_localizations.dart';
import '../../features/auth/application/auth_controller.dart';
import '../../features/auth/presentation/auth_screen.dart';

final routerProvider = Provider<GoRouter>((ref) {
  final auth = ref.watch(authControllerProvider);
  var connectionRevision = auth.connectionRevision;
  var connectionRoutePending = false;
  String? startupPath;
  var starting = auth.status == AuthStatus.restoring;
  final router = GoRouter(
    refreshListenable: auth,
    redirect: (context, state) {
      final path = state.uri.path;
      if (connectionRevision != auth.connectionRevision) {
        connectionRevision = auth.connectionRevision;
        // A user-initiated connection switch starts at home/login, not a stale
        // startup deep link. Initial profile loading preserves the deep link.
        starting = false;
        startupPath = null;
        connectionRoutePending = true;
      }
      if (auth.status == AuthStatus.restoring ||
          auth.status == AuthStatus.recovery) {
        if (starting && path != "/session") {
          startupPath ??= state.uri.toString();
        }
        return path == "/session" ? null : "/session";
      }
      if (connectionRoutePending) {
        connectionRoutePending = false;
        final destination = auth.status == AuthStatus.signedIn ? '/' : '/login';
        return path == destination ? null : destination;
      }
      if (starting) {
        starting = false;
        final intended = startupPath;
        startupPath = null;
        if (path == "/session" &&
            intended != null &&
            (auth.status == AuthStatus.signedIn ||
                intended == "/register" ||
                intended == "/login")) {
          return intended;
        }
      }
      final public = path == "/login" || path == "/register";
      if (auth.status == AuthStatus.signedOut) return public ? null : "/login";
      return public || path == "/session" ? "/" : null;
    },
    routes: [
      GoRoute(
        path: "/login",
        builder: (context, state) => const AuthScreen(key: ValueKey("login")),
      ),
      GoRoute(
        path: "/register",
        builder: (context, state) =>
            const AuthScreen(key: ValueKey("register"), register: true),
      ),
      GoRoute(
        path: "/session",
        builder: (context, state) => const SessionScreen(),
      ),
      ShellRoute(
        builder: (context, state, child) =>
            AppShell(location: state.uri.path, child: child),
        routes: [
          GoRoute(
            path: '/',
            builder: (context, state) => const HomeScreen(),
            routes: [
              GoRoute(
                path: 'settings',
                builder: (context, state) => const SettingsScreen(),
              ),
              GoRoute(
                path: 'system-status',
                builder: (context, state) => const SystemStatusScreen(),
              ),
            ],
          ),
        ],
      ),
    ],
    errorBuilder: (context, state) {
      final text = AppLocalizations.of(context)!;
      return Scaffold(
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(text.pageNotFound),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: () => context.go('/'),
                child: Text(text.backHome),
              ),
            ],
          ),
        ),
      );
    },
  );
  ref.onDispose(router.dispose);
  return router;
});

class AppShell extends StatelessWidget {
  const AppShell({super.key, required this.location, required this.child});
  final String location;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final text = AppLocalizations.of(context)!;
    const paths = ['/', '/system-status', '/settings'];
    final index = paths.indexOf(location);
    final selected = index < 0 ? 0 : index;
    final labels = [text.home, text.connection, text.settings];
    const icons = [
      Icons.grid_view_rounded,
      Icons.wifi_rounded,
      Icons.tune_rounded,
    ];
    void navigate(int value) => context.go(paths[value]);
    final wide = MediaQuery.sizeOf(context).width >= 720;
    return Scaffold(
      appBar: AppBar(
        title: const Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.water_drop_rounded),
            SizedBox(width: 8),
            Text('DalaSu'),
          ],
        ),
      ),
      body: SafeArea(
        child: Row(
          children: [
            if (wide) ...[
              NavigationRail(
                selectedIndex: selected,
                labelType: NavigationRailLabelType.all,
                onDestinationSelected: navigate,
                destinations: List.generate(
                  paths.length,
                  (i) => NavigationRailDestination(
                    icon: Icon(icons[i]),
                    label: Text(labels[i]),
                  ),
                ),
              ),
              const VerticalDivider(width: 1),
            ],
            Expanded(child: child),
          ],
        ),
      ),
      bottomNavigationBar: wide
          ? null
          : NavigationBar(
              selectedIndex: selected,
              onDestinationSelected: navigate,
              destinations: List.generate(
                paths.length,
                (i) => NavigationDestination(
                  icon: Icon(icons[i]),
                  label: labels[i],
                ),
              ),
            ),
    );
  }
}

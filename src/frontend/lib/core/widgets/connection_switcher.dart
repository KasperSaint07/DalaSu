import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../features/auth/application/auth_controller.dart';
import '../../l10n/app_localizations.dart';

/// Development-only, fixed build-time destinations; never an arbitrary URL editor.
class ConnectionSwitcher extends ConsumerWidget {
  const ConnectionSwitcher({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    if (!kDebugMode) return const SizedBox.shrink();
    final auth = ref.watch(authControllerProvider);
    final text = AppLocalizations.of(context)!;
    if (auth.profiles.isEmpty) return const SizedBox.shrink();
    return ListenableBuilder(
      listenable: auth,
      builder: (context, _) {
        final selected = auth.selectedProfile ?? auth.profiles.first;
        String label(String id) => switch (id) {
          'emulator' => text.profileEmulator,
          'usb' => text.profileUsb,
          'wifi' => text.profileWifi,
          _ => text.profileConfigured,
        };
        final hint = switch (selected.id) {
          'emulator' => text.profileEmulatorHint,
          'usb' => text.profileUsbHint,
          'wifi' => text.profileWifiHint,
          _ => text.profileConfiguredHint,
        };
        return Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(text.debugConnection),
                DropdownButton<String>(
                  key: const ValueKey('connection-profile'),
                  isExpanded: true,
                  value: selected.id,
                  items: [
                    for (final profile in auth.profiles)
                      DropdownMenuItem(
                        value: profile.id,
                        child: Text(label(profile.id)),
                      ),
                  ],
                  onChanged: auth.switching || auth.profileLoading
                      ? null
                      : (id) {
                          if (id != null && id != selected.id) {
                            auth.switchProfile(
                              auth.profiles.firstWhere((p) => p.id == id),
                            );
                          }
                        },
                ),
                SelectableText(selected.config.origin.toString()),
                const SizedBox(height: 8),
                Text(hint),
                if (!auth.profiles.any((p) => p.id == 'wifi'))
                  Text(text.profileWifiMissing),
              ],
            ),
          ),
        );
      },
    );
  }
}

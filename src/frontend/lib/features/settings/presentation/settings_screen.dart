import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/widgets/page_content.dart';
import '../../../l10n/app_localizations.dart';
import 'preferences.dart';
import '../../auth/application/auth_controller.dart';

class SettingsScreen extends ConsumerWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final text = AppLocalizations.of(context)!;
    final preferences = ref.watch(preferencesProvider);
    final controller = ref.read(preferencesProvider.notifier);
    return PageContent(
      children: [
        Text(text.settings, style: Theme.of(context).textTheme.headlineMedium),
        const SizedBox(height: 16),
        Text(ref.watch(authControllerProvider).account?.email ?? ""),
        OutlinedButton.icon(
          onPressed: () => ref.read(authControllerProvider).logout(),
          icon: const Icon(Icons.logout),
          label: Text(text.logout),
        ),
        const SizedBox(height: 24),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                DropdownButtonFormField<String>(
                  isExpanded: true,
                  key: ValueKey(preferences.locale.languageCode),
                  initialValue: preferences.locale.languageCode,
                  decoration: InputDecoration(labelText: text.language),
                  items: const [
                    DropdownMenuItem(value: 'ru', child: Text('Русский')),
                    DropdownMenuItem(value: 'kk', child: Text('Қазақша')),
                  ],
                  onChanged: (value) {
                    if (value != null) controller.setLanguage(value);
                  },
                ),
                const SizedBox(height: 24),
                DropdownButtonFormField<ThemeMode>(
                  isExpanded: true,
                  key: ValueKey(preferences.themeMode),
                  initialValue: preferences.themeMode,
                  decoration: InputDecoration(labelText: text.appearance),
                  items: [
                    DropdownMenuItem(
                      value: ThemeMode.system,
                      child: Text(text.systemTheme),
                    ),
                    DropdownMenuItem(
                      value: ThemeMode.light,
                      child: Text(text.lightTheme),
                    ),
                    DropdownMenuItem(
                      value: ThemeMode.dark,
                      child: Text(text.darkTheme),
                    ),
                  ],
                  onChanged: (value) {
                    if (value != null) controller.setTheme(value);
                  },
                ),
                const SizedBox(height: 24),
                Text(text.sessionPreferences),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

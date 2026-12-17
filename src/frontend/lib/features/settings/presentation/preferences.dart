import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

class Preferences {
  const Preferences({
    this.locale = const Locale('ru'),
    this.themeMode = ThemeMode.system,
  });
  final Locale locale;
  final ThemeMode themeMode;
}

// Session-only preferences; persistence can be introduced independently of auth.
class PreferencesController extends Notifier<Preferences> {
  @override
  Preferences build() => const Preferences();

  void setLanguage(String language) {
    if (!const ['ru', 'kk'].contains(language)) return;
    state = Preferences(locale: Locale(language), themeMode: state.themeMode);
  }

  void setTheme(ThemeMode mode) {
    state = Preferences(locale: state.locale, themeMode: mode);
  }
}

final preferencesProvider =
    NotifierProvider<PreferencesController, Preferences>(
      PreferencesController.new,
    );

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class AppConfig {
  AppConfig(String baseUrl, {String envName = 'API_BASE_URL'})
    : origin = _validate(baseUrl, envName);
  final Uri origin;

  static Uri _validate(String value, String envName) {
    final uri = Uri.tryParse(value);
    if (uri == null ||
        !const ['http', 'https'].contains(uri.scheme) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        (uri.path.isNotEmpty && uri.path != '/')) {
      throw ArgumentError(
        '$envName must be an HTTP(S) origin without a path or credentials.',
      );
    }
    return uri.replace(path: '');
  }

  String get apiBaseUrl => '${origin.toString()}/api/v1/';
}

class ConnectionProfile {
  const ConnectionProfile(this.id, this.config);
  final String id;
  final AppConfig config;
}

List<ConnectionProfile> connectionProfiles() {
  const configured = String.fromEnvironment('API_BASE_URL');
  const lan = String.fromEnvironment('DEV_LAN_API_BASE_URL');
  return profilesForEnvironment(
    debug: kDebugMode,
    web: kIsWeb,
    android: defaultTargetPlatform == TargetPlatform.android,
    configured: configured,
    lan: lan,
  );
}

@visibleForTesting
List<ConnectionProfile> profilesForEnvironment({
  required bool debug,
  required bool web,
  required bool android,
  String configured = '',
  String lan = '',
}) {
  final fallback = !web && android
      ? 'http://10.0.2.2:8000'
      : 'http://localhost:8000';
  if (!debug) {
    return [
      ConnectionProfile(
        'configured',
        AppConfig(configured.isEmpty ? fallback : configured),
      ),
    ];
  }
  if (web) {
    return [
      ConnectionProfile(
        'configured',
        AppConfig(configured.isEmpty ? fallback : configured),
      ),
      if (lan.isNotEmpty)
        ConnectionProfile(
          'wifi',
          AppConfig(lan, envName: 'DEV_LAN_API_BASE_URL'),
        ),
    ];
  }
  return [
    if (configured.isNotEmpty)
      ConnectionProfile('configured', AppConfig(configured)),
    ConnectionProfile('emulator', AppConfig('http://10.0.2.2:8000')),
    if (lan.isNotEmpty)
      ConnectionProfile(
        'wifi',
        AppConfig(lan, envName: 'DEV_LAN_API_BASE_URL'),
      ),
    ConnectionProfile('usb', AppConfig('http://127.0.0.1:8000')),
  ];
}

class ActiveConfig extends Notifier<AppConfig> {
  @override
  AppConfig build() => connectionProfiles().first.config;

  // AuthController first retires the old session, then publishes the new config.
  void select(AppConfig config) => state = AppConfig(config.origin.toString());
}

final activeConfigProvider = NotifierProvider<ActiveConfig, AppConfig>(
  ActiveConfig.new,
);
final appConfigProvider = Provider<AppConfig>(
  (ref) => ref.watch(activeConfigProvider),
);

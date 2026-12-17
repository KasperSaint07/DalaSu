import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class AppConfig {
  AppConfig(String baseUrl) : origin = _validate(baseUrl);
  final Uri origin;

  static Uri _validate(String value) {
    final uri = Uri.tryParse(value);
    if (uri == null ||
        !const ['http', 'https'].contains(uri.scheme) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        (uri.path.isNotEmpty && uri.path != '/')) {
      throw ArgumentError(
        'API_BASE_URL must be an HTTP(S) origin without a path or credentials.',
      );
    }
    return uri.replace(path: '');
  }

  String get apiBaseUrl => '${origin.toString()}/api/v1/';
}

final appConfigProvider = Provider<AppConfig>((ref) {
  const configured = String.fromEnvironment('API_BASE_URL');
  final fallback = !kIsWeb && defaultTargetPlatform == TargetPlatform.android
      ? 'http://10.0.2.2:8000'
      : 'http://localhost:8000';
  return AppConfig(configured.isEmpty ? fallback : configured);
});

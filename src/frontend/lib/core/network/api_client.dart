import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../features/settings/presentation/preferences.dart';
import '../config/app_config.dart';
import 'api_failure.dart';
import 'session_token.dart';

class ApiClient {
  ApiClient({
    required AppConfig config,
    Dio? dio,
    String? Function()? accessToken,
    String Function()? languageCode,
    this.onUnauthorized,
  }) : _config = config,
       _dio = dio ?? Dio(),
       _accessToken = accessToken ?? (() => null),
       _languageCode = languageCode ?? (() => 'ru') {
    _dio.options = BaseOptions(
      baseUrl: config.apiBaseUrl,
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 15),
      sendTimeout: const Duration(seconds: 10),
      headers: {'Accept': 'application/json'},
    );
  }

  bool _closed = false;
  final AppConfig _config;
  final Dio _dio;
  final String? Function() _accessToken;
  final String Function() _languageCode;
  final void Function()? onUnauthorized;

  Future<Response<dynamic>> request(
    String path, {
    String method = 'GET',
    Map<String, dynamic>? data,
    Map<String, dynamic>? queryParameters,
    String? idempotencyKey,
    CancelToken? cancelToken,
    bool authenticated = true,
  }) {
    // Keep tokens on the configured API origin. Relative feature paths only.
    final uri = Uri.parse(path);
    if (uri.hasScheme ||
        uri.hasAuthority ||
        path.startsWith('/') ||
        uri.pathSegments.any((segment) => segment == '..') ||
        uri.hasQuery ||
        uri.hasFragment) {
      throw ArgumentError(
        'Use an API-relative path without query or fragment.',
      );
    }
    return _send(
      path,
      method: method,
      data: data,
      queryParameters: queryParameters,
      idempotencyKey: idempotencyKey,
      cancelToken: cancelToken,
      authenticated: authenticated,
    );
  }

  Future<void> checkLiveness({CancelToken? cancelToken}) async {
    final response = await _send(
      '${_config.origin}/health/live',
      authenticated: false,
      cancelToken: cancelToken,
    );
    if (response.data is! Map || response.data['status'] != 'ok') {
      throw const ApiFailure(FailureKind.invalidResponse);
    }
  }

  Future<Response<dynamic>> _send(
    String path, {
    String method = 'GET',
    Map<String, dynamic>? data,
    Map<String, dynamic>? queryParameters,
    String? idempotencyKey,
    CancelToken? cancelToken,
    required bool authenticated,
  }) async {
    final token = authenticated ? _accessToken() : null;
    try {
      return await _dio.request<dynamic>(
        path,
        data: data,
        queryParameters: queryParameters,
        cancelToken: cancelToken,
        options: Options(
          method: method,
          headers: {
            'Accept-Language': _languageCode(),
            if (data != null) 'Content-Type': 'application/json',
            if (token != null && token.isNotEmpty)
              'Authorization': 'Bearer $token',
            'Idempotency-Key': ?idempotencyKey,
          },
        ),
      );
    } on DioException catch (error) {
      if (!_closed &&
          authenticated &&
          token != null &&
          token == _accessToken() &&
          error.response?.statusCode == 401) {
        onUnauthorized?.call();
      }
      throw ApiFailure.fromDio(error);
    }
  }

  void close() {
    _closed = true;
    _dio.close(force: true);
  }
}

final apiClientProvider = Provider<ApiClient>((ref) {
  final token = ref.watch(sessionTokenProvider);
  final client = ApiClient(
    config: ref.watch(appConfigProvider),
    accessToken: () => token.value,
    onUnauthorized: () => token.onUnauthorized?.call(),
    languageCode: () => ref.read(preferencesProvider).locale.languageCode,
  );
  ref.onDispose(client.close);
  return client;
});

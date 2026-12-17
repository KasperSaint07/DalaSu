import 'package:dio/dio.dart';

enum FailureKind { network, timeout, cancelled, server, invalidResponse }

class ApiFailure implements Exception {
  const ApiFailure(
    this.kind, {
    this.statusCode,
    this.code,
    this.requestId,
    this.message,
    this.details = const [],
  });

  final FailureKind kind;
  final int? statusCode;
  final String? code;
  final String? requestId;
  final String? message;
  final List<Map<String, dynamic>> details;

  factory ApiFailure.fromDio(DioException error) {
    final response = error.response;
    final data = response?.data;
    final envelope = data is Map ? data['error'] : null;
    final body = envelope is Map ? envelope : const {};
    String? string(Object? value) => value is String ? value : null;
    final kind = switch (error.type) {
      DioExceptionType.connectionTimeout ||
      DioExceptionType.sendTimeout ||
      DioExceptionType.receiveTimeout => FailureKind.timeout,
      DioExceptionType.cancel => FailureKind.cancelled,
      DioExceptionType.badResponse => FailureKind.server,
      _ => FailureKind.network,
    };
    final details = body['details'];
    return ApiFailure(
      kind,
      statusCode: response?.statusCode,
      code: string(body['code']),
      message: string(body['message']),
      requestId:
          string(body['request_id']) ?? response?.headers.value('x-request-id'),
      details: details is List
          ? details
                .whereType<Map>()
                .map((e) => Map<String, dynamic>.from(e))
                .toList()
          : const [],
    );
  }

  // Never stringify response bodies or request credentials in logs.
  @override
  String toString() =>
      'ApiFailure(${kind.name}, status: $statusCode, code: $code)';
}

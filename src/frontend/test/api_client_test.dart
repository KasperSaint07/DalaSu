import 'dart:convert';
import 'dart:typed_data';

import 'package:dalasu/core/config/app_config.dart';
import 'package:dalasu/core/network/api_client.dart';
import 'package:dalasu/core/network/api_failure.dart';
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';

class RecordingAdapter implements HttpClientAdapter {
  RequestOptions? last;
  int calls = 0;
  int status = 200;
  Object body = {'status': 'ok'};
  DioExceptionType? failure;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    calls++;
    last = options;
    if (failure != null) {
      throw DioException(requestOptions: options, type: failure!);
    }
    return ResponseBody.fromString(
      jsonEncode(body),
      status,
      headers: {
        Headers.contentTypeHeader: ['application/json'],
        'x-request-id': ['trace-123'],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}

void main() {
  late RecordingAdapter adapter;
  late ApiClient client;
  var language = 'ru';
  var unauthorized = 0;

  setUp(() {
    adapter = RecordingAdapter();
    language = 'ru';
    unauthorized = 0;
    client = ApiClient(
      config: AppConfig('http://localhost:8000/'),
      dio: Dio()..httpClientAdapter = adapter,
      accessToken: () => 'test-token',
      languageCode: () => language,
      onUnauthorized: () => unauthorized++,
    );
  });
  tearDown(() => client.close());

  test(
    'health is unversioned, validates body and never sends a bearer token',
    () async {
      await client.checkLiveness();
      expect(adapter.last!.uri.toString(), 'http://localhost:8000/health/live');
      expect(adapter.last!.headers.containsKey('Authorization'), isFalse);
      adapter.body = {'status': 'unexpected'};
      await expectLater(
        client.checkLiveness(),
        throwsA(
          isA<ApiFailure>().having(
            (e) => e.kind,
            'kind',
            FailureKind.invalidResponse,
          ),
        ),
      );
    },
  );

  test('API uses v1, live language, bearer and preserves PATCH null/omission and string IDs', () async {
    language = 'kk';
    await client.request(
      'fields/9223372036854775807',
      method: 'PATCH',
      data: {'notes': null},
      idempotencyKey: 'same-operation-key',
    );
    expect(adapter.last!.uri.path, '/api/v1/fields/9223372036854775807');
    expect(adapter.last!.headers['Authorization'], 'Bearer test-token');
    expect(adapter.last!.headers['Accept-Language'], 'kk');
    expect(adapter.last!.headers['Idempotency-Key'], 'same-operation-key');
    expect(adapter.last!.data, {'notes': null});
    expect(adapter.calls, 1);
  });

  test(
    'normalizes API error and calls unauthorized hook without retry',
    () async {
      adapter.status = 401;
      adapter.body = {
        'error': {
          'code': 'UNAUTHORIZED',
          'message': 'Expired',
          'details': [],
          'request_id': 'server-trace',
        },
      };
      await expectLater(
        client.request('users/me'),
        throwsA(
          isA<ApiFailure>()
              .having((e) => e.code, 'code', 'UNAUTHORIZED')
              .having((e) => e.requestId, 'trace', 'server-trace'),
        ),
      );
      expect(unauthorized, 1);
      expect(adapter.calls, 1);
    },
  );

  test('handles non-envelope errors and timeout', () async {
    adapter.status = 503;
    adapter.body = 'upstream unavailable';
    await expectLater(
      client.request('crops'),
      throwsA(
        isA<ApiFailure>().having((e) => e.requestId, 'trace', 'trace-123'),
      ),
    );
    adapter.failure = DioExceptionType.receiveTimeout;
    await expectLater(
      client.request('crops'),
      throwsA(
        isA<ApiFailure>().having((e) => e.kind, 'kind', FailureKind.timeout),
      ),
    );
  });

  test(
    'does not retry POST and preserves idempotency key on explicit retry',
    () async {
      adapter.status = 503;
      await expectLater(
        client.request(
          'irrigations',
          method: 'POST',
          data: {'applied_mm': 2},
          idempotencyKey: 'operation-1',
        ),
        throwsA(isA<ApiFailure>()),
      );
      expect(adapter.calls, 1);
      adapter.status = 201;
      await client.request(
        'irrigations',
        method: 'POST',
        data: {'applied_mm': 2},
        idempotencyKey: 'operation-1',
      );
      expect(adapter.last!.headers['Idempotency-Key'], 'operation-1');
      expect(adapter.calls, 2);
    },
  );

  test('rejects origins with paths and requests that escape API', () {
    for (final url in [
      'http://localhost/api/v1',
      'file:///tmp/a',
      'https://user:pass@host',
    ]) {
      expect(() => AppConfig(url), throwsArgumentError);
    }
    for (final path in [
      'https://other.test',
      '//other.test',
      '/users',
      '../users',
      '%2e%2e/users',
    ]) {
      expect(() => client.request(path), throwsArgumentError);
    }
    expect(adapter.calls, 0);
  });
}

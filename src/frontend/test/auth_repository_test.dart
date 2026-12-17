import 'package:dalasu/core/config/app_config.dart';
import 'package:dalasu/core/network/api_client.dart';
import 'package:dalasu/core/network/api_failure.dart';
import 'package:dalasu/features/auth/data/auth_repository.dart';
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';

import 'api_client_test.dart' show RecordingAdapter;

void main() {
  late RecordingAdapter adapter;
  late ApiClient client;
  late AuthRepository repository;
  var unauthorized = 0;
  setUp(() {
    adapter = RecordingAdapter();
    unauthorized = 0;
    client = ApiClient(
      config: AppConfig('http://localhost:8000'),
      dio: Dio()..httpClientAdapter = adapter,
      accessToken: () => 'old-token',
      onUnauthorized: () => unauthorized++,
    );
    repository = AuthRepository(client);
  });
  tearDown(() => client.close());
  test(
    'register normalizes email/name, preserves password and sends no token',
    () async {
      await repository.register(
        ' Алия ',
        ' FARMER@EXAMPLE.COM ',
        ' password with spaces ',
        'kk',
      );
      expect(adapter.last!.uri.path, '/api/v1/auth/register');
      expect(adapter.last!.data, {
        'display_name': 'Алия',
        'email': 'farmer@example.com',
        'password': ' password with spaces ',
        'language_code': 'kk',
      });
      expect(adapter.last!.headers.containsKey('Authorization'), false);
    },
  );
  test('login 401 does not invalidate an unrelated session', () async {
    adapter.status = 401;
    adapter.body = {
      'error': {'code': 'INVALID_CREDENTIALS'},
    };
    await expectLater(
      repository.login('a@b.kz', 'wrong'),
      throwsA(isA<ApiFailure>()),
    );
    expect(unauthorized, 0);
    expect(adapter.calls, 1);
    expect(adapter.last!.headers.containsKey('Authorization'), false);
  });
  test('malformed tokens are rejected and string IDs are preserved', () async {
    adapter.body = {
      'access_token': '',
      'token_type': 'bearer',
      'expires_in': 3600,
    };
    await expectLater(
      repository.login('a@b.kz', 'password'),
      throwsA(isA<ApiFailure>()),
    );
    adapter.body = {
      'id': '9223372036854775807',
      'display_name': 'Name',
      'email': 'a@b.kz',
    };
    final user = await repository.me();
    expect(user.id, '9223372036854775807');
    expect(adapter.last!.headers['Authorization'], 'Bearer old-token');
  });
}

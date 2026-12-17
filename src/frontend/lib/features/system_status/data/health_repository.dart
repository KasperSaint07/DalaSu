import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';

class HealthRepository {
  HealthRepository(this._client);
  final ApiClient _client;

  Future<void> check({CancelToken? cancelToken}) =>
      _client.checkLiveness(cancelToken: cancelToken);
}

final healthRepositoryProvider = Provider<HealthRepository>(
  (ref) => HealthRepository(ref.watch(apiClientProvider)),
);

final healthCheckProvider = FutureProvider.autoDispose<void>((ref) async {
  final cancellation = CancelToken();
  ref.onDispose(cancellation.cancel);
  await ref.watch(healthRepositoryProvider).check(cancelToken: cancellation);
}, retry: (count, error) => null);

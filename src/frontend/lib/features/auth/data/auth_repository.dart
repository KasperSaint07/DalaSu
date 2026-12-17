import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/network/api_failure.dart';

class Account {
  const Account({required this.id, required this.name, required this.email});
  final String id;
  final String name;
  final String email;
  factory Account.fromJson(dynamic data) {
    if (data is! Map ||
        data['id'] is! String ||
        data['display_name'] is! String ||
        data['email'] is! String) {
      throw const ApiFailure(FailureKind.invalidResponse);
    }
    return Account(
      id: data['id'] as String,
      name: data['display_name'] as String,
      email: data['email'] as String,
    );
  }
}

class AuthRepository {
  AuthRepository(this.client);
  final ApiClient client;
  Future<void> register(
    String name,
    String email,
    String password,
    String language,
  ) async {
    await client.request(
      'auth/register',
      method: 'POST',
      authenticated: false,
      data: {
        'display_name': name.trim(),
        'email': email.trim().toLowerCase(),
        'password': password,
        'language_code': language,
      },
    );
  }

  Future<String> login(String email, String password) async {
    final response = await client.request(
      'auth/login',
      method: 'POST',
      authenticated: false,
      data: {'email': email.trim().toLowerCase(), 'password': password},
    );
    final data = response.data;
    if (data is! Map ||
        data['access_token'] is! String ||
        (data['access_token'] as String).isEmpty ||
        data['token_type'] != 'bearer' ||
        data['expires_in'] is! int ||
        (data['expires_in'] as int) <= 0) {
      throw const ApiFailure(FailureKind.invalidResponse);
    }
    return data['access_token'] as String;
  }

  Future<Account> me() async =>
      Account.fromJson((await client.request('users/me')).data);
}

final authRepositoryProvider = Provider<AuthRepository>(
  (ref) => AuthRepository(ref.watch(apiClientProvider)),
);

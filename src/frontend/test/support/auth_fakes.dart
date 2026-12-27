import 'package:dalasu/core/config/app_config.dart';
import 'package:dalasu/core/network/api_client.dart';
import 'package:dalasu/core/network/session_token.dart';
import 'package:dalasu/features/auth/application/auth_controller.dart';
import 'package:dalasu/features/auth/data/auth_repository.dart';
import 'package:dalasu/features/auth/data/token_store.dart';

class MemoryTokenStore implements TokenStore {
  String? value;
  bool fail = false;
  @override
  Future<String?> read() async => value;
  @override
  Future<void> write(String token) async {
    if (fail) throw StateError('storage');
    value = token;
  }

  @override
  Future<void> delete() async {
    if (fail) throw StateError('storage');
    value = null;
  }
}

class FakeAuthRepository extends AuthRepository {
  FakeAuthRepository()
    : super(ApiClient(config: AppConfig('http://localhost:8000')));
  Object? failure;
  int registrations = 0;
  int logins = 0;
  Future<Account> Function()? onMe;
  Future<String> Function()? onLogin;
  @override
  Future<void> register(
    String name,
    String email,
    String password,
    String language,
  ) async {
    registrations++;
  }

  @override
  Future<String> login(String email, String password) async {
    logins++;
    if (onLogin != null) return onLogin!();
    if (failure != null) throw failure!;
    return 'test-token';
  }

  @override
  Future<Account> me() async {
    if (onMe != null) return onMe!();
    if (failure != null) throw failure!;
    return const Account(id: '1', name: 'Алия', email: 'farmer@example.com');
  }
}

AuthController signedInController() {
  final controller = AuthController(
    FakeAuthRepository(),
    MemoryTokenStore(),
    SessionToken(),
  );
  controller.status = AuthStatus.signedIn;
  controller.account = const Account(
    id: '1',
    name: 'Алия',
    email: 'farmer@example.com',
  );
  return controller;
}

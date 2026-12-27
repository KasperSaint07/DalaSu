import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

final profileStoreProvider = Provider<ProfileStore>(
  (ref) => SecureProfileStore(),
);

abstract interface class ProfileStore {
  Future<String?> read();
  Future<void> write(String id);
}

class SecureProfileStore implements ProfileStore {
  static const key = 'dalasu.connection_profile';
  final _storage = const FlutterSecureStorage();
  @override
  Future<String?> read() => _storage.read(key: key);
  @override
  Future<void> write(String id) => _storage.write(key: key, value: id);
}

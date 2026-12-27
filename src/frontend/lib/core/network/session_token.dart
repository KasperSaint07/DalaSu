import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/app_config.dart';

// Transport credentials only; no dependency on feature repositories or UI.
class SessionToken {
  String? value;
  void Function()? onUnauthorized;
}

final sessionTokenProvider = Provider<SessionToken>((ref) {
  ref.watch(appConfigProvider);
  return SessionToken();
});

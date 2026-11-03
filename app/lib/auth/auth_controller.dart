import 'package:flutter/foundation.dart';

import '../api/api_client.dart';
import '../api/models.dart';
import 'token_store.dart';

enum AuthStatus { unknown, signedOut, signedIn }

/// Sign-in state. The token itself only ever lives in [TokenStore].
class AuthController extends ChangeNotifier {
  AuthController({required this.api, required this.tokenStore});

  final ApiClient api;
  final TokenStore tokenStore;

  AuthStatus _status = AuthStatus.unknown;
  CurrentUser? _user;

  AuthStatus get status => _status;
  CurrentUser? get user => _user;

  /// On app start: a stored token is kept only if the server still accepts it. Offline,
  /// the stored token is trusted, so a tablet with no signal still opens signed in.
  Future<void> restore() async {
    final token = await tokenStore.read();
    if (token == null) {
      _set(AuthStatus.signedOut);
      return;
    }
    try {
      _user = await api.me();
      _set(AuthStatus.signedIn);
    } on ApiException catch (e) {
      if (e.kind == ApiErrorKind.unauthorized) {
        await signOut();
      } else {
        _set(AuthStatus.signedIn);
      }
    }
  }

  Future<OtpRequestResult> requestCode(String phone) => api.requestOtp(phone);

  Future<void> verifyCode(String phone, String code) async {
    final token = await api.verifyOtp(phone, code);
    await tokenStore.write(token.accessToken);
    try {
      _user = await api.me();
    } on ApiException {
      _user = null;
    }
    _set(AuthStatus.signedIn);
  }

  /// Signs out on this device. Queued events stay queued and send after the next
  /// sign-in.
  Future<void> signOut() async {
    await tokenStore.clear();
    _user = null;
    _set(AuthStatus.signedOut);
  }

  /// The API saw a 401 on an authenticated call: the token expired or was revoked.
  void handleUnauthorized() {
    if (_status == AuthStatus.signedIn) {
      signOut();
    }
  }

  void _set(AuthStatus status) {
    _status = status;
    notifyListeners();
  }
}

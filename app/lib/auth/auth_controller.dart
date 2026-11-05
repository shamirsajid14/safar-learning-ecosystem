import 'package:flutter/foundation.dart';

import '../api/api_client.dart';
import '../api/models.dart';
import 'token_store.dart';

enum AuthStatus { unknown, signedOut, signedIn }

/// Sign-in state. The tokens only ever live in [TokenStore], and only [ApiClient]
/// reads or writes them.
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
    final tokens = await tokenStore.read();
    if (tokens == null) {
      _set(AuthStatus.signedOut);
      return;
    }
    try {
      _user = await api.me();
      _set(AuthStatus.signedIn);
    } on ApiException catch (e) {
      if (e.kind == ApiErrorKind.unauthorized &&
          await tokenStore.read() == null) {
        // The refresh was refused too, so the session is over.
        _user = null;
        _set(AuthStatus.signedOut);
      } else {
        _set(AuthStatus.signedIn);
      }
    }
  }

  Future<OtpRequestResult> requestCode(String phone) => api.requestOtp(phone);

  Future<void> verifyCode(String phone, String code) async {
    await api.verifyOtp(phone, code); // saves the tokens
    try {
      _user = await api.me();
    } on ApiException {
      _user = null;
    }
    _set(AuthStatus.signedIn);
  }

  /// Signs out: revokes the refresh token on the server (best effort) and clears
  /// the tokens. Queued events stay queued and send after the next sign-in.
  Future<void> signOut() async {
    await api.logout();
    _user = null;
    _set(AuthStatus.signedOut);
  }

  /// The server refused the refresh token, so the session is over; [ApiClient] has
  /// already cleared the tokens.
  void handleSessionEnded() {
    if (_status != AuthStatus.signedOut) {
      _user = null;
      _set(AuthStatus.signedOut);
    }
  }

  void _set(AuthStatus status) {
    _status = status;
    notifyListeners();
  }
}

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// The signed-in session's tokens.
class StoredTokens {
  const StoredTokens({
    required this.accessToken,
    this.refreshToken,
    this.accessExpiresAt,
  });

  final String accessToken;

  /// Traded at `POST /auth/refresh` for a new pair. It changes on every use, so the
  /// new one must always be saved; replaying a spent one signs the user out everywhere.
  final String? refreshToken;

  /// When the access token expires (UTC), from `expires_in`.
  final DateTime? accessExpiresAt;
}

/// Where the tokens live. The real one is the platform's secure storage (Android
/// Keystore-backed); tests use [MemoryTokenStore].
abstract class TokenStore {
  Future<StoredTokens?> read();
  Future<void> write(StoredTokens tokens);
  Future<void> clear();
}

class SecureTokenStore implements TokenStore {
  SecureTokenStore([FlutterSecureStorage? storage])
    : _storage = storage ?? const FlutterSecureStorage();

  static const _access = 'safar.access_token';
  static const _refresh = 'safar.refresh_token';
  static const _expires = 'safar.access_expires_at';
  final FlutterSecureStorage _storage;

  @override
  Future<StoredTokens?> read() async {
    final access = await _storage.read(key: _access);
    if (access == null) return null;
    final expires = await _storage.read(key: _expires);
    return StoredTokens(
      accessToken: access,
      refreshToken: await _storage.read(key: _refresh),
      accessExpiresAt: expires == null ? null : DateTime.tryParse(expires),
    );
  }

  @override
  Future<void> write(StoredTokens tokens) async {
    // The refresh token first: if the app dies half-way, the newest refresh token is
    // what survives, never a spent one.
    final refresh = tokens.refreshToken;
    if (refresh != null) {
      await _storage.write(key: _refresh, value: refresh);
    } else {
      await _storage.delete(key: _refresh);
    }
    final expires = tokens.accessExpiresAt;
    if (expires != null) {
      await _storage.write(key: _expires, value: expires.toIso8601String());
    } else {
      await _storage.delete(key: _expires);
    }
    await _storage.write(key: _access, value: tokens.accessToken);
  }

  @override
  Future<void> clear() async {
    await _storage.delete(key: _access);
    await _storage.delete(key: _refresh);
    await _storage.delete(key: _expires);
  }
}

class MemoryTokenStore implements TokenStore {
  MemoryTokenStore([this._tokens]);

  StoredTokens? _tokens;

  @override
  Future<StoredTokens?> read() async => _tokens;

  @override
  Future<void> write(StoredTokens tokens) async => _tokens = tokens;

  @override
  Future<void> clear() async => _tokens = null;
}

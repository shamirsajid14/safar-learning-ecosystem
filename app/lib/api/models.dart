/// Typed request/response models for the endpoints this app uses.
/// Field names match the backend's OpenAPI schemas (`/openapi.json`).
library;

/// `POST /auth/otp/request` → `OtpRequestOut`.
class OtpRequestResult {
  const OtpRequestResult({required this.sent, this.devCode});

  final bool sent;

  /// Development only: the server returns the code so the app can be tried without SMS.
  final String? devCode;

  factory OtpRequestResult.fromJson(Map<String, dynamic> json) =>
      OtpRequestResult(
        sent: json['sent'] as bool,
        devCode: json['dev_code'] as String?,
      );
}

/// `POST /auth/otp/verify` → `TokenOut`.
class TokenResult {
  const TokenResult({
    required this.accessToken,
    required this.userId,
    required this.role,
  });

  final String accessToken;
  final String userId;
  final String role;

  factory TokenResult.fromJson(Map<String, dynamic> json) => TokenResult(
    accessToken: json['access_token'] as String,
    userId: json['user_id'] as String,
    role: json['role'] as String,
  );
}

/// `GET /auth/me` → `UserOut`.
class CurrentUser {
  const CurrentUser({
    required this.id,
    required this.role,
    required this.phone,
    this.name,
    this.guardianId,
    required this.isActive,
  });

  final String id;
  final String role;
  final String phone;
  final String? name;
  final String? guardianId;
  final bool isActive;

  factory CurrentUser.fromJson(Map<String, dynamic> json) => CurrentUser(
    id: json['id'] as String,
    role: json['role'] as String,
    phone: json['phone'] as String,
    name: json['name'] as String?,
    guardianId: json['guardian_id'] as String?,
    isActive: json['is_active'] as bool,
  );
}

/// `POST /events/batch` → `EventBatchResult`.
class EventBatchResult {
  const EventBatchResult({
    required this.accepted,
    required this.duplicates,
    required this.rejected,
  });

  final int accepted;
  final int duplicates;
  final int rejected;

  int get total => accepted + duplicates + rejected;

  factory EventBatchResult.fromJson(Map<String, dynamic> json) =>
      EventBatchResult(
        accepted: json['accepted'] as int,
        duplicates: json['duplicates'] as int,
        rejected: (json['rejected'] as int?) ?? 0,
      );

  @override
  String toString() =>
      'accepted $accepted, duplicates $duplicates, rejected $rejected';
}

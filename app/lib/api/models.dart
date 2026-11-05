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

/// `POST /auth/otp/verify` and `POST /auth/refresh` → `TokenOut`.
class TokenResult {
  const TokenResult({
    required this.accessToken,
    required this.refreshToken,
    required this.expiresIn,
    required this.userId,
    required this.role,
  });

  final String accessToken;

  /// Rotates on every refresh: always keep the newest one.
  final String refreshToken;

  /// Access-token lifetime, in seconds.
  final int expiresIn;
  final String userId;
  final String role;

  factory TokenResult.fromJson(Map<String, dynamic> json) => TokenResult(
    accessToken: json['access_token'] as String,
    refreshToken: json['refresh_token'] as String,
    expiresIn: json['expires_in'] as int,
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

/// One event the server refused, and why. It will be refused again if re-sent.
class RejectedEvent {
  const RejectedEvent({required this.eventId, required this.reason});

  final String eventId;

  /// `unregistered_activity` or `no_access`.
  final String reason;

  factory RejectedEvent.fromJson(Map<String, dynamic> json) => RejectedEvent(
    eventId: json['event_id'] as String,
    reason: json['reason'] as String,
  );
}

/// `POST /events/batch` → `EventBatchResult`.
class EventBatchResult {
  const EventBatchResult({
    required this.accepted,
    required this.duplicates,
    required this.rejected,
    this.rejectedEvents = const [],
  });

  final int accepted;
  final int duplicates;
  final int rejected;

  /// Which events were refused. Everything else in the batch was stored (accepted)
  /// or already stored (duplicate).
  final List<RejectedEvent> rejectedEvents;

  int get total => accepted + duplicates + rejected;

  factory EventBatchResult.fromJson(Map<String, dynamic> json) =>
      EventBatchResult(
        accepted: json['accepted'] as int,
        duplicates: json['duplicates'] as int,
        rejected: (json['rejected'] as int?) ?? 0,
        rejectedEvents: [
          for (final r in (json['rejected_events'] as List?) ?? const [])
            RejectedEvent.fromJson(r as Map<String, dynamic>),
        ],
      );

  @override
  String toString() =>
      'accepted $accepted, duplicates $duplicates, rejected $rejected';
}

import 'package:dio/dio.dart';

import '../auth/token_store.dart';
import 'models.dart';

enum ApiErrorKind {
  /// No response at all: offline, DNS, timeout, connection refused.
  network,

  /// 401: no token, a bad or expired token, or a refused OTP code.
  unauthorized,

  /// 403: signed in, but not allowed.
  forbidden,

  /// 422: the server's validation refused the request body.
  validation,

  /// 429: rate limited.
  rateLimited,

  /// 5xx (including 503 "can't send SMS").
  server,

  /// Anything else.
  other,
}

class ApiException implements Exception {
  const ApiException(this.kind, {this.statusCode});

  final ApiErrorKind kind;
  final int? statusCode;

  /// Worth retrying later without any change to the request.
  bool get isTransient =>
      kind == ApiErrorKind.network ||
      kind == ApiErrorKind.server ||
      kind == ApiErrorKind.rateLimited;

  // No response body or request data here on purpose: they can hold a phone number,
  // and errors end up in logs (PROJECT.md privacy rule: no personal data in logs).
  @override
  String toString() => 'ApiException(${kind.name}, status $statusCode)';
}

/// Thin typed wrapper over the backend. One instance per app; the bearer token is read
/// from [TokenStore] on every request, so signing in or out needs no rebuild.
class ApiClient {
  ApiClient({
    required String baseUrl,
    required this.tokenStore,
    this.onUnauthorized,
    Dio? dio,
  }) : _dio = dio ?? Dio() {
    _dio.options
      ..baseUrl = baseUrl
      ..connectTimeout = const Duration(seconds: 10)
      ..receiveTimeout = const Duration(seconds: 20)
      ..sendTimeout = const Duration(seconds: 20)
      ..contentType = Headers.jsonContentType
      ..responseType = ResponseType.json;
    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await tokenStore.read();
          if (token != null && options.extra['auth'] != false) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
      ),
    );
  }

  final Dio _dio;
  final TokenStore tokenStore;

  /// Called when an authenticated request comes back 401 (token expired or revoked).
  final void Function()? onUnauthorized;

  Dio get dio => _dio;

  Future<OtpRequestResult> requestOtp(String phone) async {
    final data = await _post('/auth/otp/request', {
      'phone': phone,
    }, authenticated: false);
    return OtpRequestResult.fromJson(data);
  }

  Future<TokenResult> verifyOtp(String phone, String code) async {
    final data = await _post('/auth/otp/verify', {
      'phone': phone,
      'code': code,
    }, authenticated: false);
    return TokenResult.fromJson(data);
  }

  Future<CurrentUser> me() async {
    final data = await _get('/auth/me');
    return CurrentUser.fromJson(data);
  }

  /// `POST /events/batch`. [events] are already in the wire shape (see
  /// `QueuedEvent.toJson`); the client never sends `source`.
  Future<EventBatchResult> postEventBatch(
    List<Map<String, dynamic>> events,
  ) async {
    final data = await _post('/events/batch', {'events': events});
    return EventBatchResult.fromJson(data);
  }

  Future<Map<String, dynamic>> _get(String path) =>
      _send(() => _dio.get<Map<String, dynamic>>(path), authenticated: true);

  Future<Map<String, dynamic>> _post(
    String path,
    Map<String, dynamic> body, {
    bool authenticated = true,
  }) => _send(
    () => _dio.post<Map<String, dynamic>>(
      path,
      data: body,
      options: Options(extra: {'auth': authenticated}),
    ),
    authenticated: authenticated,
  );

  Future<Map<String, dynamic>> _send(
    Future<Response<Map<String, dynamic>>> Function() call, {
    required bool authenticated,
  }) async {
    try {
      final response = await call();
      return response.data ?? const {};
    } on DioException catch (e) {
      final error = _toApiException(e);
      if (authenticated && error.kind == ApiErrorKind.unauthorized) {
        onUnauthorized?.call();
      }
      throw error;
    }
  }

  static ApiException _toApiException(DioException e) {
    final status = e.response?.statusCode;
    if (status == null) {
      return const ApiException(ApiErrorKind.network);
    }
    final kind = switch (status) {
      401 => ApiErrorKind.unauthorized,
      403 => ApiErrorKind.forbidden,
      422 => ApiErrorKind.validation,
      429 => ApiErrorKind.rateLimited,
      >= 500 => ApiErrorKind.server,
      _ => ApiErrorKind.other,
    };
    return ApiException(kind, statusCode: status);
  }
}

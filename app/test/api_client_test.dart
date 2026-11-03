import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/api/api_client.dart';
import 'package:safar/auth/token_store.dart';

import 'support/fake_http.dart';

void main() {
  late FakeHttpAdapter http;
  late MemoryTokenStore tokens;
  late int unauthorizedCalls;
  late ApiClient api;

  setUp(() {
    http = FakeHttpAdapter();
    tokens = MemoryTokenStore();
    unauthorizedCalls = 0;
    api = ApiClient(
      baseUrl: 'http://backend.test',
      tokenStore: tokens,
      onUnauthorized: () => unauthorizedCalls++,
      dio: Dio()..httpClientAdapter = http,
    );
  });

  test(
    'requestOtp sends the phone without a token and reads dev_code',
    () async {
      await tokens.write('old-token');
      http.on(
        'POST',
        '/auth/otp/request',
        (_) => const FakeResponse(200, {'sent': true, 'dev_code': '123456'}),
      );

      final result = await api.requestOtp('+923001234567');

      expect(result.sent, isTrue);
      expect(result.devCode, '123456');
      expect(http.requests.single.data, {'phone': '+923001234567'});
      expect(
        http.requests.single.headers.containsKey('Authorization'),
        isFalse,
      );
    },
  );

  test('a production response has no dev_code', () async {
    http.on(
      'POST',
      '/auth/otp/request',
      (_) => const FakeResponse(200, {'sent': true, 'dev_code': null}),
    );
    expect((await api.requestOtp('+923001234567')).devCode, isNull);
  });

  test('verifyOtp parses the token', () async {
    http.on(
      'POST',
      '/auth/otp/verify',
      (_) => const FakeResponse(200, {
        'access_token': 'jwt',
        'token_type': 'bearer',
        'user_id': '7d0f7c38-7c4b-4bd4-9c7e-8f2b0f0a1a11',
        'role': 'guardian',
      }),
    );

    final token = await api.verifyOtp('+923001234567', '123456');

    expect(token.accessToken, 'jwt');
    expect(token.role, 'guardian');
    expect(http.requests.single.data, {
      'phone': '+923001234567',
      'code': '123456',
    });
  });

  test('a refused code is unauthorized but does not sign anyone out', () async {
    http.on(
      'POST',
      '/auth/otp/verify',
      (_) => const FakeResponse(401, {'detail': 'wrong code'}),
    );

    await expectLater(
      api.verifyOtp('+923001234567', '000000'),
      throwsA(
        isA<ApiException>().having(
          (e) => e.kind,
          'kind',
          ApiErrorKind.unauthorized,
        ),
      ),
    );
    expect(unauthorizedCalls, 0);
  });

  test('authenticated calls carry the bearer token from the store', () async {
    await tokens.write('jwt-abc');
    http.on(
      'GET',
      '/auth/me',
      (_) => const FakeResponse(200, {
        'id': '7d0f7c38-7c4b-4bd4-9c7e-8f2b0f0a1a11',
        'role': 'guardian',
        'phone': '+923001234567',
        'name': null,
        'guardian_id': null,
        'is_active': true,
      }),
    );

    final me = await api.me();

    expect(me.role, 'guardian');
    expect(http.requests.single.headers['Authorization'], 'Bearer jwt-abc');
  });

  test('a 401 on an authenticated call reports the expired session', () async {
    await tokens.write('expired');
    http.on('GET', '/auth/me', (_) => const FakeResponse(401));

    await expectLater(api.me(), throwsA(isA<ApiException>()));
    expect(unauthorizedCalls, 1);
  });

  test('postEventBatch sends {events: [...]} and parses the counts', () async {
    await tokens.write('jwt');
    http.on(
      'POST',
      '/events/batch',
      (_) => const FakeResponse(200, {
        'accepted': 2,
        'duplicates': 1,
        'rejected': 0,
      }),
    );
    final events = [
      {'event_id': 'a'},
      {'event_id': 'b'},
      {'event_id': 'c'},
    ];

    final result = await api.postEventBatch(events);

    expect(result.accepted, 2);
    expect(result.duplicates, 1);
    expect(result.total, 3);
    expect(http.requests.single.data, {'events': events});
  });

  group('errors map to kinds', () {
    for (final (status, kind) in [
      (403, ApiErrorKind.forbidden),
      (422, ApiErrorKind.validation),
      (429, ApiErrorKind.rateLimited),
      (503, ApiErrorKind.server),
      (404, ApiErrorKind.other),
    ]) {
      test('$status → ${kind.name}', () async {
        http.on('POST', '/events/batch', (_) => FakeResponse(status));
        await expectLater(
          api.postEventBatch(const []),
          throwsA(
            isA<ApiException>()
                .having((e) => e.kind, 'kind', kind)
                .having((e) => e.statusCode, 'status', status),
          ),
        );
      });
    }

    test('no connection → network, and it is transient', () async {
      http.on('POST', '/events/batch', (_) => const FakeResponse.offline());
      await expectLater(
        api.postEventBatch(const []),
        throwsA(
          isA<ApiException>()
              .having((e) => e.kind, 'kind', ApiErrorKind.network)
              .having((e) => e.isTransient, 'transient', isTrue),
        ),
      );
    });
  });

  test('the error text never includes the request body', () {
    const e = ApiException(ApiErrorKind.validation, statusCode: 422);
    expect(e.toString(), isNot(contains('+92')));
  });
}

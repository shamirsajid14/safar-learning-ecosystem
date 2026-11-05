import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/api/api_client.dart';
import 'package:safar/app.dart';
import 'package:safar/auth/auth_controller.dart';
import 'package:safar/auth/token_store.dart';
import 'package:safar/locale_controller.dart';
import 'package:safar/services.dart';

import 'support/fake_http.dart';

const _me = {
  'id': '7d0f7c38-7c4b-4bd4-9c7e-8f2b0f0a1a11',
  'role': 'guardian',
  'phone': '+923001234567',
  'name': null,
  'guardian_id': null,
  'is_active': true,
};

class _Harness {
  _Harness() {
    api = ApiClient(
      baseUrl: 'http://backend.test',
      tokenStore: tokens,
      onSessionEnded: () => auth.handleSessionEnded(),
      dio: Dio()..httpClientAdapter = http,
    );
    auth = AuthController(api: api, tokenStore: tokens);
    http
      ..on(
        'POST',
        '/auth/otp/request',
        (_) => const FakeResponse(200, {'sent': true, 'dev_code': '654321'}),
      )
      ..on('POST', '/auth/otp/verify', (r) {
        final code = (r.data as Map)['code'];
        return code == '654321'
            ? const FakeResponse(200, {
                'access_token': 'jwt',
                'token_type': 'bearer',
                'refresh_token': 'refresh-1',
                'expires_in': 604800,
                'user_id': '7d0f7c38-7c4b-4bd4-9c7e-8f2b0f0a1a11',
                'role': 'guardian',
              })
            : const FakeResponse(401, {'detail': 'wrong code'});
      })
      ..on('GET', '/auth/me', (_) => const FakeResponse(200, _me))
      ..on('POST', '/auth/logout', (_) => const FakeResponse(204));
  }

  final http = FakeHttpAdapter();
  final tokens = MemoryTokenStore();
  final languages = MemoryLanguageStore();
  late final ApiClient api;
  late final AuthController auth;
  late final LocaleController locale = LocaleController(store: languages);

  Future<void> pump(WidgetTester tester) async {
    await tester.runAsync(auth.restore);
    await tester.pumpWidget(
      SafarApp(
        services: Services(api: api, auth: auth, locale: locale, queue: null),
      ),
    );
    await tester.pumpAndSettle();
  }
}

Future<void> _enterPhoneAndSend(WidgetTester tester, String phone) async {
  await tester.enterText(find.byKey(const Key('phone-field')), phone);
  await tester.tap(find.byKey(const Key('send-code')));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('phone → code → signed in, with the dev code shown in debug', (
    tester,
  ) async {
    final h = _Harness();
    await h.pump(tester);

    expect(find.text('Your phone number'), findsOneWidget);
    await _enterPhoneAndSend(tester, '0300-1234567');

    expect(
      (h.http.requests.single.data as Map)['phone'],
      '+923001234567',
      reason: 'normalised before sending',
    );
    expect(find.byKey(const Key('code-field')), findsOneWidget);
    expect(find.textContaining('654321'), findsOneWidget);

    await tester.enterText(find.byKey(const Key('code-field')), '654321');
    await tester.tap(find.byKey(const Key('verify-code')));
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('signed-in')), findsOneWidget);
    expect((await h.tokens.read())?.accessToken, 'jwt');
    expect((await h.tokens.read())?.refreshToken, 'refresh-1');
  });

  testWidgets('an invalid phone number is caught without a request', (
    tester,
  ) async {
    final h = _Harness();
    await h.pump(tester);

    await _enterPhoneAndSend(tester, '12345');

    expect(find.textContaining('Pakistani mobile number'), findsOneWidget);
    expect(h.http.requests, isEmpty);
  });

  testWidgets('a wrong code shows a gentle message and stays signed out', (
    tester,
  ) async {
    final h = _Harness();
    await h.pump(tester);
    await _enterPhoneAndSend(tester, '03001234567');

    await tester.enterText(find.byKey(const Key('code-field')), '111111');
    await tester.tap(find.byKey(const Key('verify-code')));
    await tester.pumpAndSettle();

    expect(find.textContaining("didn't work"), findsOneWidget);
    expect(h.auth.status, AuthStatus.signedOut);
    expect(await h.tokens.read(), isNull);
  });

  testWidgets('a short code is caught without a request', (tester) async {
    final h = _Harness();
    await h.pump(tester);
    await _enterPhoneAndSend(tester, '03001234567');
    h.http.requests.clear();

    await tester.enterText(find.byKey(const Key('code-field')), '123');
    await tester.tap(find.byKey(const Key('verify-code')));
    await tester.pumpAndSettle();

    expect(find.text('The code has 6 digits.'), findsOneWidget);
    expect(h.http.requests, isEmpty);
  });

  testWidgets('offline shows the connection message', (tester) async {
    final h = _Harness();
    h.http.on('POST', '/auth/otp/request', (_) => const FakeResponse.offline());
    await h.pump(tester);

    await _enterPhoneAndSend(tester, '03001234567');

    expect(find.textContaining("Can't reach Safar"), findsOneWidget);
    expect(find.byKey(const Key('phone-field')), findsOneWidget);
  });

  testWidgets('"use a different number" goes back to the phone screen', (
    tester,
  ) async {
    final h = _Harness();
    await h.pump(tester);
    await _enterPhoneAndSend(tester, '03001234567');

    await tester.tap(find.byKey(const Key('change-number')));
    await tester.pumpAndSettle();

    expect(find.byKey(const Key('phone-field')), findsOneWidget);
  });

  testWidgets('Urdu is right-to-left; Roman Urdu is left-to-right', (
    tester,
  ) async {
    final h = _Harness();
    await h.pump(tester);

    Future<void> pick(String key) async {
      await tester.tap(find.byKey(const Key('language-switch')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(Key(key)).last);
      await tester.pumpAndSettle();
    }

    TextDirection direction() =>
        Directionality.of(tester.element(find.byType(Scaffold)));

    await pick('language-urdu');
    expect(find.text('آپ کا فون نمبر'), findsOneWidget);
    expect(direction(), TextDirection.rtl);
    expect(h.languages.value, 'urdu', reason: 'the choice is saved');

    await pick('language-romanUrdu');
    expect(find.text('Aap ka phone number'), findsOneWidget);
    expect(direction(), TextDirection.ltr);

    await pick('language-english');
    expect(find.text('Your phone number'), findsOneWidget);
  });

  testWidgets('a saved token opens straight to home', (tester) async {
    final h = _Harness();
    await h.tokens.write(
      const StoredTokens(accessToken: 'jwt', refreshToken: 'refresh-1'),
    );
    await h.pump(tester);
    expect(find.byKey(const Key('signed-in')), findsOneWidget);

    await tester.tap(find.byKey(const Key('sign-out')));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('phone-field')), findsOneWidget);
    expect(await h.tokens.read(), isNull);
    final logout = h.http.requests.where((r) => r.path == '/auth/logout');
    expect(logout.single.data, {'refresh_token': 'refresh-1'});
  });

  for (final (name, size) in [
    ('tablet landscape', const Size(2560, 1600)),
    ('tablet portrait', const Size(1600, 2560)),
    ('phone portrait', const Size(1080, 2400)),
  ]) {
    testWidgets('lays out without overflow: $name, all languages', (
      tester,
    ) async {
      tester.view.physicalSize = size;
      tester.view.devicePixelRatio = 2;
      addTearDown(tester.view.reset);
      final h = _Harness();
      await h.pump(tester);
      for (final language in AppLanguage.values) {
        await h.locale.set(language);
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      }
      await _enterPhoneAndSend(tester, '03001234567');
      for (final language in AppLanguage.values) {
        await h.locale.set(language);
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      }
    });
  }
}

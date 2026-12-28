import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/l10n/gen/app_localizations.dart';
import 'package:safar/onboarding/onboarding_store.dart';
import 'package:safar/services.dart';
import 'package:safar/ui/privacy_screen.dart';

import 'support/app_harness.dart';
import 'support/fake_http.dart';

void main() {
  for (final account in [false, true]) {
    testWidgets(
      'guardian verifies ${account ? "account in Urdu" : "one child in English"} before requesting deletion',
      (tester) async {
        final harness = AppHarness(signedIn: true);
        harness.serverChildren.addAll([
          childJson('a', 'Ali'),
          childJson('b', 'Sara'),
        ]);
        const path = '/privacy/deletion-requests';
        final history = <Map<String, dynamic>>[];
        harness.http.on('GET', path, (_) => FakeResponse(200, history));
        harness.http.on(
          'POST',
          '$path/receipt',
          (_) => const FakeResponse(200, {'completed': false}),
        );
        harness.http.on('POST', path, (request) {
          final data = request.data as Map;
          final ids = data['child_ids'] as List;
          harness.serverChildren.removeWhere((row) => ids.contains(row['id']));
          history.add({
            'id': '12345678-1234',
            'scope': data['scope'],
            'child_ids': ids,
            'status': 'processing',
          });
          return FakeResponse(202, history.first);
        });
        final store = harness.onboardingStore;
        await store.write('safar.play.a.active-run', 'test');
        await store.write('safar.play.b.finish-run', 'sibling');
        await tester.runAsync(harness.auth.restore);
        await tester.pumpWidget(
          ServicesScope(
            services: harness.services,
            child: MaterialApp(
              locale: Locale(account ? 'ur' : 'en'),
              localizationsDelegates: AppLocalizations.localizationsDelegates,
              supportedLocales: AppLocalizations.supportedLocales,
              home: const PrivacyScreen(),
            ),
          ),
        );
        await harness.settle(tester);
        final l = AppLocalizations.of(
          tester.element(find.byType(PrivacyScreen)),
        );
        Future<void> tap(Finder finder) async {
          if (finder.evaluate().isEmpty) {
            await tester.scrollUntilVisible(
              finder,
              160,
              scrollable: find.byType(Scrollable).first,
            );
          }
          await tester.ensureVisible(finder);
          await tester.pumpAndSettle();
          await tester.tap(finder);
          await harness.settle(tester);
        }

        await tap(find.byKey(Key(account ? 'privacy-account' : 'privacy-a')));
        expect(find.text('Sara'), account ? findsOneWidget : findsNothing);
        expect(find.text(l.privacyHelp), findsOneWidget);
        await tap(find.byKey(const Key('privacy-confirm')));
        await tap(find.text(l.loginSendCode));
        expect(history, isEmpty);
        await tester.enterText(find.byKey(const Key('privacy-code')), '654321');
        await tester.pump();
        await tap(find.byKey(const Key('privacy-submit')));
        expect(find.text(l.privacyProcessing), findsOneWidget);
        expect(history.single['child_ids'], account ? ['a', 'b'] : ['a']);
        expect(await store.read('safar.play.a.active-run'), isNull);
        expect(
          await store.read('safar.play.b.finish-run'),
          account ? null : 'sibling',
        );
        final req = harness.http.requests.singleWhere(
          (r) => r.path == path && r.method == 'POST',
        );
        expect((req.data as Map)['code'], '654321');
        expect(req.headers['Idempotency-Key'], isNotEmpty);
        if (account) {
          expect(
            await store.read(OnboardingStore.receiptKey),
            req.headers['Idempotency-Key'],
          );
        }
        expect(tester.takeException(), isNull);
      },
    );
  }
}

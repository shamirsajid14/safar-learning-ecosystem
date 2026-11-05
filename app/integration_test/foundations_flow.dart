// The foundations slice, end to end against a real local backend. Shared by the
// device runner (integration_test/foundations_test.dart) and the host runner
// (test_e2e/foundations_backend_test.dart).
//
// It signs in through the real login screens (reading the debug-only dev code),
// onboards a test child through the API as that guardian, queues events through the
// debug screen and the queue, syncs them, re-sends them, and sends one event for a
// child this guardian can't play as. It prints the child id and event ids so the rows
// can be checked in signal_events.
//
// Waits on real I/O let real time pass (`tester.runAsync`) and pump in between, so the
// same flow works under the host test binding (fake clock) and on a device.
import 'dart:math';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/api/api_client.dart';
import 'package:safar/app.dart';
import 'package:safar/events/queued_event.dart';
import 'package:safar/services.dart';
import 'package:uuid/uuid.dart';

Future<void> _pumpUntil(
  WidgetTester tester,
  Finder finder, {
  Duration timeout = const Duration(seconds: 20),
}) async {
  final end = DateTime.now().add(timeout);
  while (DateTime.now().isBefore(end)) {
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 100)),
    );
    await tester.pump(const Duration(milliseconds: 100));
    if (finder.evaluate().isNotEmpty) return;
  }
  throw TestFailure('timed out waiting for $finder');
}

/// Runs [f] in the test's own zone (where the app's HTTP connections live) and keeps
/// real time moving until it completes.
Future<T> _io<T>(WidgetTester tester, Future<T> Function() f) async {
  var done = false;
  final future = f().whenComplete(() => done = true);
  final end = DateTime.now().add(const Duration(seconds: 30));
  while (!done && DateTime.now().isBefore(end)) {
    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 20)),
    );
    await tester.pump(const Duration(milliseconds: 20));
  }
  if (!done) throw TestFailure('timed out waiting for I/O');
  return future;
}

QueuedEvent _trial(String childId, Map<String, dynamic> payload) {
  const uuid = Uuid();
  return QueuedEvent.create(
    childId: childId,
    sessionId: uuid.v4(),
    activityRunId: uuid.v4(),
    activity: 'stars_not_clouds',
    eventType: 'response',
    payload: payload,
  );
}

/// [services] must be fresh: signed out, with an empty queue.
Future<void> runFoundationsFlow(WidgetTester tester, Services services) async {
  final queue = services.queue!;
  // Manual syncs only, so every count below is deterministic.
  services.auth.addListener(queue.stop);

  await tester.pumpWidget(SafarApp(services: services));
  await tester.pump();

  // 1. Sign in through the real screens, with a random test number each run.
  final rnd = Random();
  final local = '0300${List.generate(7, (_) => rnd.nextInt(10)).join()}';
  final phone = '+92${local.substring(1)}';
  await tester.enterText(find.byKey(const Key('phone-field')), local);
  await tester.tap(find.byKey(const Key('send-code')));
  await _pumpUntil(tester, find.byKey(const Key('dev-code')));

  final devText = tester.widget<Text>(find.byKey(const Key('dev-code'))).data!;
  final code = RegExp(r'\d{6}').firstMatch(devText)!.group(0)!;
  await tester.enterText(find.byKey(const Key('code-field')), code);
  await tester.tap(find.byKey(const Key('verify-code')));
  await _pumpUntil(tester, find.byKey(const Key('signed-in')));
  final first = await _io(tester, services.auth.tokenStore.read);
  expect(first?.refreshToken, isNotNull, reason: 'both tokens stored');
  expect(first?.accessExpiresAt, isNotNull);
  expect(services.auth.user?.role, 'guardian');

  // 1b. Refresh: concurrent callers share one rotation, and the new pair is saved.
  final refreshes = await _io(
    tester,
    () => Future.wait([
      services.api.refresh(staleAccessToken: first!.accessToken),
      services.api.refresh(staleAccessToken: first.accessToken),
    ]),
  );
  expect(refreshes, everyElement(RefreshResult.refreshed));
  final second = await _io(tester, services.auth.tokenStore.read);
  expect(second!.refreshToken, isNot(first!.refreshToken));
  expect(second.accessToken, isNot(first.accessToken));
  expect(
    (await _io(tester, services.api.me)).role,
    'guardian',
    reason: 'the new access token works',
  );

  // 2. Onboard a test child as this guardian. The onboarding screens are the next
  // slice; this is test data only.
  final onboarded = await _io(
    tester,
    () => services.api.postJson('/onboarding', {
      'guardian_name': 'Integration Test',
      'guardian_relationship': 'guardian',
      'guardian_phone': phone,
      'child_name': 'Test Child',
      'date_of_birth': '2018-05-01',
      'area': 'other',
      'schooling': 'home_school',
      'home_languages': ['urdu'],
      'consent': {'terms': true, 'audio': false, 'video': false},
    }),
  );
  final childId = onboarded['child_id'] as String;
  // ignore: avoid_print
  print('E2E_CHILD_ID=$childId');

  // 3. Queue 3 events through the debug screen and sync them from it.
  await tester.tap(find.byKey(const Key('open-queue')));
  await tester.pumpAndSettle();
  await tester.enterText(find.byKey(const Key('debug-child-id')), childId);
  await tester.pump();
  await tester.tap(find.byKey(const Key('add-test-events')));
  await _pumpUntil(tester, find.text('Waiting to send: 3'));
  await tester.tap(find.byKey(const Key('sync-now')));
  await _pumpUntil(tester, find.text('Waiting to send: 0'));
  expect(queue.lastSync!.ok, isTrue);
  expect(queue.lastSync!.delivered, 3);
  expect(find.textContaining('3 new'), findsOneWidget);

  // 4. Idempotent re-send: the same 3 events (same event_ids) go a second time, as
  // if the first response had been lost.
  final again = [
    for (var i = 0; i < 3; i++)
      _trial(childId, {
        'trial_type': 'go',
        'responded': true,
        'reaction_ms': 300 + i,
      }),
  ];
  for (final e in again) {
    await _io(tester, () => queue.enqueue(e));
  }
  var outcome = await _io(tester, queue.syncNow);
  expect(outcome.delivered, 3);
  for (final e in again) {
    await _io(tester, () => queue.store.add(e));
  }
  await _io(tester, queue.refreshCounts);
  expect(queue.pendingCount, 3);
  outcome = await _io(tester, queue.syncNow);
  expect(outcome.ok, isTrue);
  expect(outcome.delivered, 0);
  expect(outcome.duplicates, 3);
  expect(queue.pendingCount, 0);

  // 5. An event for a child this guardian can't play as is refused, and kept.
  await _io(
    tester,
    () => queue.enqueue(
      _trial(const Uuid().v4(), {
        'trial_type': 'nogo',
        'responded': false,
        'reaction_ms': null,
      }),
    ),
  );
  outcome = await _io(tester, queue.syncNow);
  expect(outcome.ok, isTrue);
  expect(outcome.parked, 1);
  expect(queue.parkedCount, 1);
  expect(queue.pendingCount, 0);

  // ignore: avoid_print
  print('E2E_EVENT_IDS=${again.map((e) => e.eventId).join(',')}');

  // 6. Sign out from the home screen: the refresh token is revoked on the server.
  await tester.pageBack();
  await tester.pumpAndSettle();
  final beforeLogout = (await _io(tester, services.auth.tokenStore.read))!;
  await tester.tap(find.byKey(const Key('sign-out')));
  await _pumpUntil(tester, find.byKey(const Key('phone-field')));
  expect(await _io(tester, services.auth.tokenStore.read), isNull);
  final status = await _io(
    tester,
    () => services.api.dio
        .post<dynamic>(
          '/auth/refresh',
          data: {'refresh_token': beforeLogout.refreshToken},
        )
        .then(
          (r) => r.statusCode,
          onError: (Object e) {
            return (e as DioException).response?.statusCode;
          },
        ),
  );
  expect(status, 401, reason: 'logout revoked the refresh token');
  await tester.pumpWidget(const SizedBox());
  // Let the HTTP client's idle keep-alive timer run out.
  services.api.dio.close(force: true);
  await tester.pump(const Duration(seconds: 20));
}

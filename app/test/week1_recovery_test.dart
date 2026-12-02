import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/api/models.dart';
import 'package:safar/events/event_queue.dart';
import 'package:safar/events/event_store.dart';
import 'package:safar/events/queued_event.dart';
import 'package:safar/ui/stars_not_clouds_screen.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'support/app_harness.dart';
import 'support/fake_http.dart';

const schedule = {
  'phase': 'week1',
  'day_index': 1,
  'activities': [starsNotClouds],
};

void main() {
  sqfliteFfiInit();

  testWidgets(
    'a reopened child merges accepted and pending trials on Continue',
    (tester) async {
      const run = 'cc09de21-83de-4ed1-a05a-40f98882cca5';
      final trialOrder = List.generate(80, (i) => i % 4 == 3 ? 'nogo' : 'go');
      final store = (await tester.runAsync(
        () =>
            EventStore.open(inMemoryDatabasePath, factory: databaseFactoryFfi),
      ))!;
      final queue = EventQueue(
        store: store,
        send: (events) async => EventBatchResult(
          accepted: events.length,
          duplicates: 0,
          rejected: 0,
        ),
      );
      addTearDown(() async {
        queue.dispose();
        await store.close();
      });
      await tester.runAsync(() async {
        for (final index in [1, 2]) {
          await queue.enqueue(
            QueuedEvent.create(
              childId: 'child',
              sessionId: 'session',
              activityRunId: run,
              activity: starsNotClouds,
              eventType: 'response',
              eventId: starsResponseId(run, index),
              payload: {
                'trial_type': 'go',
                'responded': false,
                'reaction_ms': null,
              },
            ),
          );
        }
      });
      final h = AppHarness(signedIn: true)..queue = queue;
      h.serverChildren.addAll([
        childJson('child', 'Ali'),
        childJson('other', 'Sara'),
      ]);
      h.http
        ..on(
          'GET',
          '/children/other/today',
          (_) => const FakeResponse(200, schedule),
        )
        ..on(
          'GET',
          '/children/child/today',
          (_) => FakeResponse(200, {
            ...schedule,
            'resumable_run': {
              'session_id': 'session',
              'run_id': run,
              'activity': starsNotClouds,
              'activity_version': '2.0.0',
              'trial_order': trialOrder,
              'accepted_event_ids': [
                starsResponseId(run, 0),
                starsResponseId(run, 1),
              ],
            },
          }),
        );
      await h.pump(tester);
      await tester.tap(find.byKey(const Key('child-other')));
      await h.settle(tester);
      expect(find.text('Continue'), findsNothing);
      final change = find.byKey(const Key('change-child'));
      await tester.ensureVisible(change);
      await tester.tap(change);
      await h.settle(tester);
      await tester.tap(find.byKey(const Key('child-child')));
      await h.settle(tester);
      await tester.tap(find.text('Continue'));
      await h.settle(tester);
      final game = tester.widget<StarsNotCloudsScreen>(
        find.byType(StarsNotCloudsScreen),
      );
      expect(game.sessionId, 'session');
      expect(game.runId, run);
      expect(game.trialOrder, trialOrder);
      expect(game.savedEventIds, {
        for (final index in [0, 1, 2]) starsResponseId(run, index),
      });
      expect(h.http.requests.where((r) => r.method == 'POST'), isEmpty);

      await tester.tap(find.byKey(const Key('stars-start')));
      await tester.pump();
      expect(find.text('Cloud'), findsOneWidget);
      await tester.tap(find.byKey(const Key('stars-target')));
      await h.settle(tester);
      final pending = (await tester.runAsync(() => store.pending(null)))!;
      expect(pending.map((e) => e.eventId), [
        for (final index in [1, 2, 3]) starsResponseId(run, index),
      ]);
      await tester.pumpWidget(const SizedBox.shrink());
    },
  );

  testWidgets('a finished activity stays finished after reopening Today', (
    tester,
  ) async {
    final h = AppHarness(signedIn: true);
    h.serverChildren.add(childJson('child', 'Ali'));
    h.http.on(
      'GET',
      '/children/child/today',
      (_) => const FakeResponse(200, {
        ...schedule,
        'finished_activities': [starsNotClouds],
      }),
    );
    await h.pump(tester);
    await tester.tap(find.byKey(const Key('child-child')));
    await h.settle(tester);
    expect(find.text('Done for now'), findsOneWidget);
    expect(find.byKey(const Key('play-stars_not_clouds')), findsNothing);
  });
}

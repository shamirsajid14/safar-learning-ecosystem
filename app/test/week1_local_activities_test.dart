import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/config.dart';
import 'package:safar/events/event_queue.dart';
import 'package:safar/events/event_store.dart';
import 'package:safar/l10n/gen/app_localizations.dart';
import 'package:safar/services.dart';
import 'package:safar/ui/game_launcher.dart';
import 'package:safar/ui/week1_local/week1_local_screen.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'support/app_harness.dart';
import 'support/fake_http.dart';

void main() {
  sqfliteFfiInit();

  test(
    'the Today launcher includes all local games only with the test flag',
    () {
      for (final activity in localWeek1Keys) {
        expect(
          GameLauncher.isRegistered(activity),
          AppConfig.localWeek1Activities,
        );
      }
    },
  );

  testWidgets('Today resumes the next unanswered face for Day 2', (
    tester,
  ) async {
    const runId = '23d697fa-8a6e-40c9-8f2e-7bb2536c3056';
    final store = (await tester.runAsync(
      () => EventStore.open(inMemoryDatabasePath, factory: databaseFactoryFfi),
    ))!;
    final queue = EventQueue(
      store: store,
      send: (_) async => throw StateError('offline fixture'),
    );
    addTearDown(() async {
      queue.dispose();
      await store.close();
    });
    final harness = AppHarness(signedIn: true)..queue = queue;
    harness.serverChildren.add(childJson('child', 'Ali'));
    final run = LocalRun(
      GameLaunchContext(
        childId: 'child',
        ageBand: '8_10',
        sessionId: 'session',
        runId: runId,
        activity: 'how_does_she_feel',
        queue: queue,
        comfort: harness.comfort,
      ),
    );
    harness.http.on(
      'GET',
      '/children/child/today',
      (_) => FakeResponse(200, {
        'phase': 'week1',
        'day_index': 2,
        'activities': [
          'watch_the_pond',
          'how_does_she_feel',
          'story_and_questions',
        ],
        'resumable_run': {
          'session_id': 'session',
          'run_id': runId,
          'activity': 'how_does_she_feel',
          'activity_version': '2.0.0',
          'trial_order': [],
          'accepted_event_ids': [run.id('step-face-2-0')],
        },
      }),
    );
    await harness.pump(tester);
    await tester.tap(find.byKey(const Key('child-child')));
    await harness.settle(tester);
    final play = find.byKey(const Key('play-how_does_she_feel'));
    await tester.ensureVisible(play);
    await tester.tap(play);
    await harness.settle(tester);
    expect(find.byType(LocalWeek1Activity), findsOneWidget);
    await tester.tap(find.byKey(const Key('local-week1-start')));
    await harness.settle(tester);
    expect(find.text('2 of 15'), findsOneWidget);
    expect(
      harness.http.requests.where((request) => request.method == 'POST'),
      isEmpty,
    );
  }, skip: !AppConfig.localWeek1Activities);

  for (final activity in localWeek1Keys) {
    testWidgets('$activity starts, plays, and saves its event contract', (
      tester,
    ) async {
      const child = 'local-test-child';
      final harness = AppHarness(signedIn: true);
      harness.http.on(
        'GET',
        '/children/$child/audio-consent',
        (_) => const FakeResponse(200, {
          'audio_consent_active': false,
          'allowed_activities': ['name_the_picture', 'retell_the_story'],
          'default_content_type': 'audio/wav',
        }),
      );
      final played = <String>[];
      const channel = MethodChannel('safar/word_audio');
      final messenger =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      messenger.setMockMethodCallHandler(channel, (call) async {
        if (call.method == 'play') played.add(call.arguments as String);
        return null;
      });
      addTearDown(() => messenger.setMockMethodCallHandler(channel, null));

      final store = (await tester.runAsync(
        () =>
            EventStore.open(inMemoryDatabasePath, factory: databaseFactoryFfi),
      ))!;
      final queue = EventQueue(
        store: store,
        send: (_) async => throw StateError('offline fixture'),
      );
      addTearDown(() async {
        queue.dispose();
        await store.close();
      });
      final launch = GameLaunchContext(
        childId: child,
        ageBand: '8_10',
        sessionId: '6e5f37c1-be4f-4c1b-8dfb-745445753a71',
        runId: '23d697fa-8a6e-40c9-8f2e-7bb2536c3056',
        activity: activity,
        queue: queue,
        comfort: harness.comfort,
        dayIndex: switch (activity) {
          'how_does_she_feel' || 'story_and_questions' => 2,
          'follow_instructions' || 'oops_try_again' || 'level_choice' => 3,
          'read_and_answer' || 'retell_the_story' => 7,
          _ => 1,
        },
      );

      await tester.pumpWidget(
        ServicesScope(
          services: harness.services,
          child: MaterialApp(
            localizationsDelegates: AppLocalizations.localizationsDelegates,
            supportedLocales: AppLocalizations.supportedLocales,
            home: Builder(
              builder: (context) => Scaffold(
                body: TextButton(
                  onPressed: () async {
                    final result = await Navigator.of(context).push<String>(
                      MaterialPageRoute(
                        builder: (_) => LocalWeek1Activity(launch: launch),
                      ),
                    );
                    if (context.mounted)
                      Navigator.of(context).push<void>(
                        MaterialPageRoute(
                          builder: (_) =>
                              Scaffold(body: Text('Result $result')),
                        ),
                      );
                  },
                  child: const Text('Open local activity'),
                ),
              ),
            ),
          ),
        ),
      );

      Future<void> tap(Finder finder) async {
        await tester.ensureVisible(finder);
        await tester.pumpAndSettle();
        await tester.tap(finder);
        await harness.settle(tester);
      }

      await tap(find.text('Open local activity'));
      final capture =
          activity == 'name_the_picture' || activity == 'retell_the_story';
      if (capture) {
        expect(find.byKey(const Key('audio-record')), findsNothing);
        await tap(find.byKey(const Key('audio-skip')));
        expect(find.text('Result skipped'), findsOneWidget);
      } else if (activity == 'sensory_setup') {
        await tap(find.byType(SwitchListTile).first);
        await tap(find.byKey(const Key('local-comfort-done')));
        expect(harness.comfort.prefs.calmMode, isTrue);
        expect(find.text('Result completed'), findsOneWidget);
      } else {
        await tap(find.byKey(const Key('local-week1-start')));
        final startListening = find.byKey(const Key('local-week1-listen'));
        final replay = find.byKey(const Key('local-week1-replay'));
        final finish = find.byKey(const Key('local-week1-finish'));
        for (var step = 0; step < 40 && finish.evaluate().isEmpty; step++) {
          if (startListening.evaluate().isNotEmpty) {
            await tap(startListening);
            if (activity == 'story_and_questions' && step == 0)
              await tap(replay);
          }
          final options = find.byWidgetPredicate(
            (widget) =>
                widget.key is ValueKey<String> &&
                (widget.key! as ValueKey<String>).value.startsWith(
                  'local-option-',
                ),
          );
          await tap(options.first);
        }
        await tap(finish);
        expect(find.text('Result completed'), findsOneWidget);
      }

      final events = (await tester.runAsync(() => store.pending(null)))!;
      expect(events, isNotEmpty);
      expect(
        events.map((event) => event.eventId).toSet(),
        hasLength(events.length),
      );
      expect(
        events.map((event) => event.body['activity']),
        everyElement(activity),
      );
      final bodies = events.map((event) => event.body).toList();
      switch (activity) {
        case 'sensory_setup':
          expect(bodies.first['payload'], {
            'setting': 'calm_mode',
            'value': 'on',
          });
        case 'how_does_she_feel':
          expect(bodies, hasLength(15));
          expect(
            (bodies.first['payload'] as Map).keys,
            unorderedEquals(['target', 'selected', 'reaction_ms']),
          );
        case 'story_and_questions':
          expect(played.first, endsWith('story-0.wav'));
          expect(bodies.first['event_type'], 'hint');
          expect(
            bodies.where(
              (body) => (body['payload'] as Map)['after_replay'] == true,
            ),
            hasLength(2),
          );
        case 'follow_instructions':
          expect(
            bodies.where(
              (body) => (body['payload'] as Map)['phase'] == 'vocab_check',
            ),
            hasLength(3),
          );
          expect(
            bodies.where(
              (body) => (body['payload'] as Map).containsKey('steps_followed'),
            ),
            hasLength(8),
          );
        case 'oops_try_again':
          expect(bodies.map((body) => body['event_type']), contains('retry'));
        case 'level_choice':
          expect(
            bodies.where(
              (body) => (body['payload'] as Map)['phase'] == 'choice',
            ),
            hasLength(2),
          );
        case 'read_and_answer':
          expect(bodies.single['payload'], {
            'phase': 'decoding_probe',
            'level': 'none',
          });
        case 'name_the_picture' || 'retell_the_story':
          expect(bodies.single['event_type'], 'skip');
        case 'what_would_you_do' || 'about_me':
          expect(bodies, hasLength(6));
      }
    });
  }
}

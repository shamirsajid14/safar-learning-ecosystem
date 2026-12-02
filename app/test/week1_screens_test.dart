import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/locale_controller.dart';

import 'support/app_harness.dart';
import 'support/fake_http.dart';

void main() {
  testWidgets('guardian progress retries and marks only reported days', (
    tester,
  ) async {
    final h = AppHarness(signedIn: true);
    h.serverChildren.add(childJson('child', 'Ali'));
    var result = const FakeResponse.offline();
    h.http.on('GET', '/children/child/week1-progress', (_) => result);
    await h.pump(tester);
    await tester.tap(find.byKey(const Key('view-progress-child')));
    await h.settle(tester);
    expect(find.textContaining("Can't reach Safar"), findsOneWidget);

    result = const FakeResponse(200, {
      'child_id': 'child',
      'total_days': 4,
      'completed_day_indices': [1, 3],
    });
    await tester.tap(find.text('Try again'));
    await h.settle(tester);
    for (var day = 1; day <= 4; day++) {
      final tile = tester.widget<ListTile>(
        find.byKey(Key('progress-day-$day')),
      );
      expect(
        (tile.subtitle! as Text).data,
        day.isOdd ? 'Complete' : 'Not completed yet',
      );
    }
    expect(find.byKey(const Key('progress-day-5')), findsNothing);

    await h.locale.set(AppLanguage.urdu);
    await h.settle(tester);
    expect(
      Directionality.of(
        tester.element(find.byKey(const Key('progress-day-1'))),
      ),
      TextDirection.rtl,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'Today preserves server schedule order and lists re-offers after it',
    (tester) async {
      final h = AppHarness(signedIn: true);
      h.serverChildren.add(childJson('child', 'Ali'));
      h.http.on(
        'GET',
        '/children/child/today',
        (_) => const FakeResponse(200, {
          'phase': 'week1',
          'day_index': 2,
          'activities': ['which_word', 'sensory_setup', 'stars_not_clouds'],
          'reoffer': ['watch_the_pond'],
        }),
      );
      await h.pump(tester);
      await tester.tap(find.byKey(const Key('child-child')));
      await h.settle(tester);
      final order = [
        'which_word',
        'sensory_setup',
        'stars_not_clouds',
        'watch_the_pond',
      ];
      final positions = [
        for (final activity in order)
          tester.getTopLeft(find.byKey(Key('activity-$activity'))).dy,
      ];
      expect(positions, orderedEquals([...positions]..sort()));
      expect(find.text('Day 2'), findsOneWidget);
      expect(find.text('Try again if you like'), findsOneWidget);
    },
  );
}

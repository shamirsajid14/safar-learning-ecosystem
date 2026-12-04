import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:safar/locale_controller.dart';

import 'support/app_harness.dart';
import 'support/fake_http.dart';

void main() {
  testWidgets('retry after an offline launch restores guardian controls', (
    tester,
  ) async {
    final h = AppHarness(signedIn: true);
    h.serverChildren.add(childJson('child', 'Ali'));
    h.http
      ..on('GET', '/auth/me', (_) => const FakeResponse.offline())
      ..on('GET', '/me/children', (_) => const FakeResponse.offline());
    await h.pump(tester);
    expect(find.byKey(const Key('children-failed')), findsOneWidget);
    h.http
      ..on('GET', '/auth/me', (_) => const FakeResponse(200, meJson))
      ..on('GET', '/me/children', (_) => FakeResponse(200, h.serverChildren));
    await tester.tap(find.text('Try again'));
    await h.settle(tester);
    expect(find.byKey(const Key('view-progress-child')), findsOneWidget);
  });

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

  testWidgets('empty guardian progress still shows every scheduled day', (
    tester,
  ) async {
    final h = AppHarness(signedIn: true);
    h.serverChildren.add(childJson('child', 'Ali'));
    h.http.on(
      'GET',
      '/children/child/week1-progress',
      (_) => const FakeResponse(200, {
        'total_days': 3,
        'completed_day_indices': [],
      }),
    );
    await h.pump(tester);
    await tester.tap(find.byKey(const Key('view-progress-child')));
    await h.settle(tester);
    expect(find.text('Not completed yet'), findsNWidgets(3));
    expect(find.byIcon(Icons.check_circle), findsNothing);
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

  testWidgets(
    'Today distinguishes the current day and API completions in RTL',
    (tester) async {
      tester.view.physicalSize = const Size(360, 740);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);

      final h = AppHarness(signedIn: true);
      h.serverChildren.add(childJson('child', 'Ali'));
      h.http
        ..on(
          'GET',
          '/children/child/today',
          (_) => const FakeResponse(200, {
            'phase': 'week1',
            'day_index': 2,
            'activities': ['stars_not_clouds', 'which_word'],
          }),
        )
        ..on(
          'GET',
          '/children/child/week1-progress',
          (_) => const FakeResponse(200, {
            'total_days': 4,
            'completed_day_indices': [1, 3],
          }),
        );
      await h.pump(tester);
      await tester.tap(find.byKey(const Key('child-child')));
      await h.settle(tester);

      final firstDay = find.byKey(const Key('today-day-1'));
      final currentDay = find.byKey(const Key('today-day-2'));
      final thirdDay = find.byKey(const Key('today-day-3'));
      expect(find.text('Day 2 of 4'), findsOneWidget);
      expect(tester.widget<Container>(firstDay).child, isA<Icon>());
      expect(tester.widget<Container>(thirdDay).child, isA<Icon>());
      expect(tester.widget<Container>(currentDay).child, isNull);
      expect(
        tester.getSize(currentDay).width,
        greaterThan(tester.getSize(firstDay).width),
      );

      await h.locale.set(AppLanguage.urdu);
      await h.settle(tester);
      expect(
        tester.getTopLeft(firstDay).dx,
        greaterThan(tester.getTopLeft(currentDay).dx),
      );

      await h.locale.set(AppLanguage.romanUrdu);
      await h.settle(tester);
      expect(
        tester.getTopLeft(firstDay).dx,
        lessThan(tester.getTopLeft(currentDay).dx),
      );
      expect(tester.takeException(), isNull);
    },
  );
}

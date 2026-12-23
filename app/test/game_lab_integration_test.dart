import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/app_harness.dart';

void main() {
  testWidgets('Settings opens the Game Lab and returns from a game', (
    tester,
  ) async {
    final harness = AppHarness(signedIn: true);
    harness.serverChildren.add(childJson('child-1', 'Ali'));
    await harness.pump(tester);

    final settings = find.byKey(const Key('picker-settings'));
    await tester.ensureVisible(settings);
    await tester.tap(settings);
    await harness.settle(tester);

    final launcher = find.byKey(const Key('settings-debug-game-lab'));
    await tester.ensureVisible(launcher);
    await tester.tap(launcher);
    await harness.settle(tester);

    const memoryMatch = Key('Play Memory Match');
    expect(find.byKey(memoryMatch), findsOneWidget);
    expect(find.byKey(const Key('Play Potion Panic')), findsOneWidget);
    await tester.ensureVisible(find.byKey(memoryMatch));
    await tester.tap(find.byKey(memoryMatch));
    await harness.settle(tester);
    expect(find.text('Choose your first card.'), findsOneWidget);

    await tester.binding.handlePopRoute();
    await harness.settle(tester);
    expect(find.byKey(memoryMatch), findsOneWidget);

    final back = find.byKey(const Key('game-lab-back'));
    await tester.ensureVisible(back);
    await tester.tap(back);
    await harness.settle(tester);
    expect(launcher, findsOneWidget);
  });
}

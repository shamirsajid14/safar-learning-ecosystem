import 'dart:async';

import 'package:flutter/material.dart';
import 'package:safar_game_lab/safar_game_lab.dart';

import '../events/queued_event.dart';
import '../l10n/gen/app_localizations.dart';
import 'color_blocks_page.dart';
import 'common.dart';
import 'game_launcher.dart';

class PracticeGameRun extends StatefulWidget {
  const PracticeGameRun({super.key, required this.game, required this.launch});

  final PracticeGame game;
  final GameLaunchContext launch;

  @override
  State<PracticeGameRun> createState() => _PracticeGameRunState();
}

class _PracticeGameRunState extends State<PracticeGameRun> {
  Future<void> _writes = Future.value();
  final _unsaved = <QueuedEvent>[];
  bool _started = false;
  bool _completed = false;
  bool _leaving = false;
  late bool _ready = widget.game != PracticeGame.mangoHarvest;

  void _record(String type, Map<String, Object> payload) {
    if (_leaving) return;
    _started = true;
    _completed |= type == 'complete';
    final launch = widget.launch;
    final event = QueuedEvent.create(
      childId: launch.childId,
      sessionId: launch.sessionId,
      activityRunId: launch.runId,
      activity: launch.activity,
      eventType: type,
      payload: payload,
    );
    _writes = _writes.then((_) => _save(event));
  }

  Future<void> _save(QueuedEvent event) async {
    try {
      await widget.launch.queue.enqueue(event);
    } on Exception {
      _unsaved.add(event);
    }
  }

  Future<void> _leave() async {
    if (_leaving) return;
    setState(() => _leaving = true);
    await _writes;
    final retry = List<QueuedEvent>.of(_unsaved);
    _unsaved.clear();
    for (final event in retry) {
      await _save(event);
    }
    if (!mounted) return;
    if (_unsaved.isNotEmpty) {
      setState(() => _leaving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(AppLocalizations.of(context).practiceSaveRetry)),
      );
      return;
    }
    Navigator.of(context).pop(
      _completed
          ? 'completed'
          : _started
          ? 'quit'
          : 'skipped',
    );
  }

  @override
  Widget build(BuildContext context) => PopScope<String>(
    canPop: false,
    onPopInvokedWithResult: (popped, _) {
      if (!popped) unawaited(_leave());
    },
    child: _buildGame(context),
  );

  Widget _buildGame(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final title = activityLabel(l10n, widget.game.activity);
    final instructions = switch (widget.game) {
      PracticeGame.mangoHarvest => l10n.practiceGuideMangoHarvest,
      PracticeGame.memoryMatch => l10n.practiceGuideMemoryMatch,
      PracticeGame.shapeSort => l10n.practiceGuideShapeSort,
      PracticeGame.fireflyRescue => l10n.practiceGuideFireflyRescue,
      PracticeGame.riverRangers => l10n.practiceGuideRiverRangers,
      PracticeGame.littleRailwayMaster => l10n.practiceGuideLittleRailwayMaster,
      PracticeGame.jungleExpedition => l10n.practiceGuideJungleExpedition,
      PracticeGame.penguinPicnic => l10n.practiceGuidePenguinPicnic,
      PracticeGame.gardenGuardian => l10n.practiceGuideGardenGuardian,
      PracticeGame.potionPanic => l10n.practiceGuidePotionPanic,
    };
    if (!_ready) {
      return ColorBlocksPage(
        title: title,
        onBack: _leave,
        body: Column(
          children: [
            Text(instructions),
            const SizedBox(height: 16),
            BigButton(
              label: l10n.practiceStartRound,
              onPressed: () => setState(() => _ready = true),
            ),
          ],
        ),
      );
    }
    return ListenableBuilder(
      listenable: widget.launch.comfort,
      child: widget.game.buildScreen(),
      builder: (context, child) => PracticeGameScope(
        title: title,
        instructions: instructions,
        startLabel: l10n.practiceStartRound,
        backLabel: l10n.practiceBack,
        soundEnabled: widget.launch.comfort.prefs.soundEnabled,
        onSignal: _record,
        child: IgnorePointer(ignoring: _leaving, child: child),
      ),
    );
  }
}

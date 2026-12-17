import 'dart:async';

import 'package:flutter/material.dart';

import '../l10n/gen/app_localizations.dart';
import 'activity_clay.dart';
import 'safar_theme.dart';

/// Keeps answer order stable while allowing cards to wrap at a narrow width.
class ActivityOptions extends StatelessWidget {
  const ActivityOptions({super.key, required this.children, this.spacing = 12});

  final List<Widget> children;
  final double spacing;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final twoColumns =
          children.length > 1 &&
          constraints.maxWidth >= 428 &&
          MediaQuery.textScalerOf(context).scale(16) < 24;
      final width = twoColumns
          ? (constraints.maxWidth - spacing) / 2
          : constraints.maxWidth;
      return Wrap(
        alignment: WrapAlignment.center,
        spacing: spacing,
        runSpacing: spacing,
        children: [
          for (final child in children) SizedBox(width: width, child: child),
        ],
      );
    },
  );
}

/// Updates the timer label alone, leaving the scored stimulus tree untouched.
class ActivityRoundStatus extends StatefulWidget {
  const ActivityRoundStatus({
    super.key,
    required this.elapsed,
    required this.running,
    required this.completed,
    required this.total,
  });

  final Stopwatch elapsed;
  final bool running;
  final int completed;
  final int total;

  @override
  State<ActivityRoundStatus> createState() => _ActivityRoundStatusState();
}

class _ActivityRoundStatusState extends State<ActivityRoundStatus> {
  Timer? _refresh;

  void _updateRefresh() {
    _refresh?.cancel();
    _refresh = widget.running
        ? Timer.periodic(const Duration(seconds: 1), (_) => setState(() {}))
        : null;
  }

  @override
  void initState() {
    super.initState();
    _updateRefresh();
  }

  @override
  void didUpdateWidget(covariant ActivityRoundStatus oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.running != widget.running) _updateRefresh();
  }

  @override
  void dispose() {
    _refresh?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final elapsed = widget.elapsed.elapsed;
    final time =
        '${elapsed.inMinutes}:${(elapsed.inSeconds % 60).toString().padLeft(2, '0')}';
    final progress = l10n.week1RoundProgress(widget.completed, widget.total);
    return Wrap(
      alignment: WrapAlignment.center,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: 12,
      runSpacing: 4,
      children: [
        Text(progress),
        // This is intentionally not a live region. It stays quiet during play.
        Semantics(
          label: l10n.week1ElapsedTime(time),
          excludeSemantics: true,
          child: Chip(
            avatar: const Icon(Icons.timer_outlined, size: 18),
            label: Text(time, textDirection: TextDirection.ltr),
          ),
        ),
      ],
    );
  }
}

/// Self-contained examples use no run, trial, or event queue.
class ActivityPracticeExample extends StatefulWidget {
  const ActivityPracticeExample({
    super.key,
    required this.instructions,
    required this.icons,
    required this.labels,
    required this.answerOrder,
    this.samples = const [],
  });

  final String instructions;
  final List<IconData> icons;
  final List<String> labels;
  final List<int> answerOrder;
  final List<IconData> samples;

  @override
  State<ActivityPracticeExample> createState() =>
      _ActivityPracticeExampleState();
}

class _ActivityPracticeExampleState extends State<ActivityPracticeExample> {
  int _position = 0;
  bool _tryAgain = false;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final done = _position == widget.answerOrder.length;
    return ExpansionTile(
      title: Text(l10n.week1PracticeExample),
      childrenPadding: const EdgeInsets.only(bottom: 12),
      children: [
        Text(widget.instructions, textAlign: TextAlign.center),
        const SizedBox(height: 10),
        if (widget.samples.isNotEmpty)
          Wrap(
            alignment: WrapAlignment.center,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            children: [
              for (final (index, icon) in widget.samples.indexed) ...[
                if (index > 0)
                  const Icon(Icons.arrow_forward_rounded, size: 16),
                ExcludeSemantics(
                  child: ClayTrialIcon(icon, size: 26, tint: SafarColors.teal),
                ),
              ],
            ],
          ),
        if (!done) ...[
          const SizedBox(height: 10),
          ActivityOptions(
            children: [
              for (final (index, icon) in widget.icons.indexed)
                FilledButton.tonalIcon(
                  icon: Icon(icon),
                  label: Text(widget.labels[index]),
                  style: FilledButton.styleFrom(
                    minimumSize: const Size.fromHeight(52),
                  ),
                  onPressed: () => setState(() {
                    _tryAgain = widget.answerOrder[_position] != index;
                    if (!_tryAgain) _position++;
                  }),
                ),
            ],
          ),
          if (_tryAgain)
            Semantics(
              liveRegion: true,
              child: Text(l10n.week1PracticeTryAgain),
            ),
        ] else ...[
          Semantics(liveRegion: true, child: Text(l10n.week1PracticeDone)),
          TextButton(
            onPressed: () => setState(() {
              _position = 0;
              _tryAgain = false;
            }),
            child: Text(l10n.tryAgain),
          ),
        ],
      ],
    );
  }
}

class ActivityListeningCue extends StatelessWidget {
  const ActivityListeningCue({
    super.key,
    required this.playing,
    required this.ready,
  });

  final bool playing;
  final bool ready;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final text = playing
        ? l10n.week1ListeningPlaying
        : ready
        ? l10n.week1ListeningReady
        : l10n.week1ListeningStart;
    return Semantics(
      liveRegion: true,
      child: Wrap(
        alignment: WrapAlignment.center,
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 8,
        children: [
          ExcludeSemantics(
            child: Icon(playing ? Icons.volume_up_rounded : Icons.hearing),
          ),
          Text(text, textAlign: TextAlign.center),
        ],
      ),
    );
  }
}

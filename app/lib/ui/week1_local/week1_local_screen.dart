import 'dart:async';

import 'package:flutter/material.dart' hide Step;
import 'package:uuid/uuid.dart';

import '../../events/queued_event.dart';
import '../../l10n/gen/app_localizations.dart';
import '../activity_clay.dart';
import '../activity_page.dart';
import '../activity_play_details.dart';
import '../color_blocks_page.dart';
import '../common.dart';
import '../game_launcher.dart';
import '../safar_theme.dart';
import '../word_audio.dart';
import 'lesson.dart';
import 'local_media_and_comfort.dart';
import 'tower_scene.dart';

const localWeek1Keys = [
  'sensory_setup',
  'how_does_she_feel',
  'story_and_questions',
  'follow_instructions',
  'oops_try_again',
  'level_choice',
  'name_the_picture',
  'what_would_you_do',
  'about_me',
  'read_and_answer',
  'retell_the_story',
];

class LocalRun {
  const LocalRun(this.launch);

  final GameLaunchContext launch;

  String id(String slot) =>
      const Uuid().v5(launch.runId, '${launch.activity}:$slot');
  bool saved(String slot) => launch.savedEventIds.contains(id(slot));

  Future<void> record(
    String slot,
    String type, [
    Map<String, Object?> data = const {},
  ]) => launch.queue.enqueue(
    QueuedEvent.create(
      childId: launch.childId,
      sessionId: launch.sessionId,
      activityRunId: launch.runId,
      activity: launch.activity,
      eventType: type,
      payload: data,
      eventId: id(slot),
    ),
  );
}

class LocalWeek1Activity extends StatelessWidget {
  const LocalWeek1Activity({super.key, required this.launch});

  final GameLaunchContext launch;

  @override
  Widget build(BuildContext context) {
    final run = LocalRun(launch);
    final day = launch.dayIndex ?? 1;
    return switch (launch.activity) {
      'sensory_setup' => LocalComfortActivity(run: run),
      'name_the_picture' ||
      'retell_the_story' => LocalRecordingActivity(run: run),
      final activity => _LessonScreen(
        run: run,
        lesson: switch (activity) {
          'how_does_she_feel' => emotionLesson(day),
          'story_and_questions' => storyLesson(day),
          'follow_instructions' => instructionsLesson(),
          'oops_try_again' => towerLesson(day, true),
          'level_choice' => towerLesson(day, false),
          'what_would_you_do' => socialLesson(),
          'about_me' => aboutLesson(),
          'read_and_answer' => readingLesson(),
          _ => throw ArgumentError.value(activity, 'activity'),
        },
      ),
    };
  }
}

class _LessonScreen extends StatefulWidget {
  const _LessonScreen({required this.run, required this.lesson});

  final LocalRun run;
  final Lesson lesson;

  @override
  State<_LessonScreen> createState() => _LessonScreenState();
}

class _LessonScreenState extends State<_LessonScreen> {
  final _clock = Stopwatch();
  final _picks = <String>[];
  final _heard = <String>{};
  final _replayed = <String>{};
  var _index = 0;
  var _ready = true;
  var _paused = false;
  var _saving = false;
  var _playing = false;
  var _audioError = false;
  var _showChoiceSaved = false;
  var _showTowerFall = false;
  var _rebuiltTower = false;
  String? _result;
  Future<void> Function()? _failedSave;

  LocalRun get _run => widget.run;
  List<Step> get _steps => widget.lesson.steps;
  Step get _step => _steps[_index];
  bool get _isSetbackTower => _run.launch.activity == 'oops_try_again';
  bool get _hasIllustratedChoices =>
      _run.launch.activity == 'what_would_you_do' ||
      _run.launch.activity == 'about_me';

  @override
  void initState() {
    super.initState();
    for (final step in _steps) {
      if (_run.saved('end-${step.id}')) _result = 'completed';
      if (step.audio case final audio?) {
        if (_run.saved('hint-$audio')) {
          _replayed.add(audio);
          _heard.add(audio);
        }
        // A stored answer proves playback finished. A remaining question for
        // the same story can resume without giving an extra listen.
        if (_run.saved('step-${step.id}')) _heard.add(audio);
      }
    }
    if (_run.saved('quit')) _result = 'quit';
    _advanceSaved();
  }

  void _advanceSaved() {
    while (_index < _steps.length && _run.saved('step-${_step.id}')) {
      _index++;
    }
    if (_index == _steps.length) _result ??= 'completed';
  }

  @override
  void dispose() {
    if (_playing) unawaited(stopWord());
    super.dispose();
  }

  void _start() {
    setState(() {
      _ready = false;
      _paused = false;
      _clock.start();
    });
  }

  void _pause() {
    _clock.stop();
    setState(() {
      _paused = true;
      _ready = true;
      _showTowerFall = false;
    });
  }

  Future<void> _persist(Future<void> Function() save, VoidCallback next) async {
    if (_saving) return;
    setState(() {
      _saving = true;
      _failedSave = null;
    });
    try {
      await save();
      if (mounted) setState(next);
    } on Exception {
      if (mounted) setState(() => _failedSave = () => _persist(save, next));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  void _choose(Choice choice) {
    if (_saving || _playing || _result != null || _failedSave != null) return;
    final step = _step;
    setState(() => _picks.add(choice.value));
    if (_picks.length < step.taps) return;
    final answer = step.answer(
      _picks,
      _clock.elapsedMilliseconds,
      _replayed.contains(step.audio),
    );
    final slot = '${answer.finish ? 'end' : 'step'}-${step.id}';
    unawaited(
      _persist(() => _run.record(slot, answer.type, answer.payload), () {
        _picks.clear();
        _showChoiceSaved = _hasIllustratedChoices;
        if (_isSetbackTower) {
          _showTowerFall = step.id.startsWith('build-');
          _rebuiltTower = step.id.startsWith('rebuild-');
        }
        _clock.reset();
        _audioError = false;
        _index++;
        _advanceSaved();
        if (answer.finish) _result = 'completed';
      }),
    );
  }

  void _quit() {
    if (_saving) return;
    if (_playing) unawaited(stopWord());
    final tower = _run.launch.activity == 'oops_try_again';
    final stage = _index < _steps.length ? _step.id : '';
    final payload = tower && stage.startsWith('setback-')
        ? {'setback_id': 'tower-${_run.launch.dayIndex ?? 1}'}
        : <String, Object?>{};
    unawaited(
      _persist(
        () => _run.record(
          'quit',
          tower && payload.isEmpty ? 'tap' : 'quit',
          tower && payload.isEmpty
              ? {
                  'action': stage.startsWith('rebuild-')
                      ? 'left_after_setback'
                      : 'left_before_setback',
                }
              : payload,
        ),
        () => _result = 'quit',
      ),
    );
  }

  Future<void> _listen(String audio, {required bool replay}) async {
    if (_playing || _saving || _failedSave != null) return;
    if (replay && _replayed.contains(audio)) return;
    setState(() {
      _playing = true;
      _audioError = false;
    });
    try {
      await playWordAsset('assets/week1_local_audio/$audio.wav');
      if (!mounted || _result != null || _saving) return;
      if (replay) {
        await _persist(
          () => _run.record('hint-$audio', 'hint'),
          () => _replayed.add(audio),
        );
      }
      if (mounted && _result == null)
        setState(() {
          _heard.add(audio);
          _clock
            ..reset()
            ..start();
        });
    } on Object {
      if (mounted) setState(() => _audioError = true);
    } finally {
      if (mounted) setState(() => _playing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final lesson = widget.lesson;
    return ActivityPlayShell(
      title: activityLabel(l10n, _run.launch.activity),
      icon: lesson.icon,
      color: SafarColors.lavender,
      art: lesson.art,
      instructions: localText(locale, lesson.instructions),
      doneStatus: _result,
      ready: _ready,
      paused: _paused,
      hasProgress: _index > 0,
      resumeDetail: _index > 0 && _index < _steps.length
          ? l10n.week1ResumeStep(_index + 1)
          : null,
      resultArt: _rebuiltTower && _result == 'completed'
          ? const TowerScene(stage: TowerStage.rebuilt, animate: true)
          : null,
      saving: _saving,
      hasUnsavedError: _failedSave != null,
      onStartOrResume: _start,
      onPause: _playing ? null : _pause,
      onQuit: _quit,
      onRetrySave: () => unawaited(_failedSave!()),
      onFinish: () => Navigator.of(context).pop(_result),
      startButtonKey: const Key('local-week1-start'),
      finishButtonKey: const Key('local-week1-finish'),
      playBody: _result == null && _index < _steps.length
          ? _prompt(context, locale, l10n)
          : const SizedBox.shrink(),
    );
  }

  Widget _prompt(BuildContext context, Locale locale, AppLocalizations l10n) {
    final step = _step;
    final audio = step.audio;
    final heard = audio == null || _heard.contains(audio);
    final sound = _run.launch.comfort.prefs.soundEnabled;
    final setback = step.id.startsWith('setback-');
    final sceneIcon = step.icon;
    final hasIllustratedScene = _hasIllustratedChoices && step.scene != null;
    return Padding(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            localProgress(locale, _index + 1, _steps.length),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 12),
          if (step.emotion case final emotion?)
            Center(
              child: _Face(
                emotion: emotion,
                variant: _index + (_run.launch.dayIndex ?? 0),
              ),
            ),
          if (_isSetbackTower)
            TowerScene(
              key: ValueKey(step.id),
              stage: setback ? TowerStage.setback : TowerStage.ready,
              animate: setback && _showTowerFall,
            )
          else if (sceneIcon != null && !hasIllustratedScene)
            Center(
              child: ClayTrialIcon(
                sceneIcon,
                size: 74,
                tint: const Color(0xFFA36576),
              ),
            ),
          if (step.scene case final scene?)
            ClayPanel(
              child: Column(
                children: [
                  if (sceneIcon != null && hasIllustratedScene) ...[
                    ClayTrialIcon(
                      sceneIcon,
                      size: 66,
                      tint: const Color(0xFFA36576),
                    ),
                    const SizedBox(height: 8),
                  ],
                  Text(
                    localText(locale, scene),
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                ],
              ),
            ),
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 10),
            child: Text(
              localText(
                locale,
                heard
                    ? step.prompt
                    : _run.launch.activity == 'story_and_questions'
                    ? listenStory
                    : listenFirst,
              ),
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleLarge,
            ),
          ),
          if (audio != null && !sound) ...[
            SafarNotice(l10n.comfortSoundMutedNotice),
            OutlinedButton(
              onPressed: () async {
                await _run.launch.comfort.setSoundEnabled(true);
                if (mounted) setState(() {});
              },
              child: Text(l10n.comfortTurnSoundOn),
            ),
          ],
          if (_showChoiceSaved)
            Semantics(
              liveRegion: true,
              child: Text(l10n.week1ChoiceSaved, textAlign: TextAlign.center),
            ),
          if (_audioError) SafarNotice(l10n.wordAudioError, error: true),
          if (audio != null && sound && !_audioError) ...[
            ActivityListeningCue(playing: _playing, ready: heard),
            const SizedBox(height: 12),
          ],
          if (audio != null && !heard)
            BigButton(
              key: const Key('local-week1-listen'),
              label: l10n.wordListen,
              busy: _playing,
              onPressed: sound ? () => _listen(audio, replay: false) : null,
            ),
          if (heard) ...[
            if (step.taps > 1)
              Text(
                l10n.copyPatternProgress(_picks.length, step.taps),
                textAlign: TextAlign.center,
              ),
            const SizedBox(height: 8),
            ActivityOptions(
              spacing: 8,
              children: [
                for (final choice in step.choices)
                  FilledButton.tonal(
                    key: ValueKey('local-option-${choice.value}'),
                    style: FilledButton.styleFrom(
                      minimumSize: const Size.fromHeight(58),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 12,
                        vertical: 10,
                      ),
                      backgroundColor: SafarColors.lavender,
                      foregroundColor: SafarColors.navy,
                    ),
                    onPressed: _saving || _playing
                        ? null
                        : () => _choose(choice),
                    child: Wrap(
                      crossAxisAlignment: WrapCrossAlignment.center,
                      alignment: WrapAlignment.center,
                      spacing: 10,
                      runSpacing: 6,
                      children: [
                        if (choice.icon case final icon?)
                          ClayTrialIcon(
                            icon,
                            size: _hasIllustratedChoices ? 42 : 29,
                            tint: choice.tint ?? const Color(0xFF7762A8),
                          ),
                        Text(
                          localText(locale, choice.label),
                          textAlign: TextAlign.center,
                        ),
                      ],
                    ),
                  ),
              ],
            ),
            if (audio != null && !_replayed.contains(audio))
              OutlinedButton(
                key: const Key('local-week1-replay'),
                onPressed: _playing || _saving || !sound || _picks.isNotEmpty
                    ? null
                    : () => _listen(audio, replay: true),
                child: Text(l10n.wordReplay),
              ),
          ],
        ],
      ),
    );
  }
}

class _Face extends StatelessWidget {
  const _Face({required this.emotion, required this.variant});

  final String emotion;
  final int variant;

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: CustomPaint(
      painter: _FacePainter(emotion, variant),
      size: const Size.square(142),
    ),
  );
}

class _FacePainter extends CustomPainter {
  const _FacePainter(this.emotion, this.variant);

  final String emotion;
  final int variant;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 140, size.height / 140);
    final ink = Paint()..color = const Color(0xFF342436);
    final skin = [
      const Color(0xFFC48457),
      const Color(0xFFA76749),
      const Color(0xFFE2A473),
    ][variant % 3];
    final head = const Rect.fromLTWH(24, 18, 92, 112);
    canvas.drawOval(
      head.shift(const Offset(0, 4)),
      Paint()..color = const Color(0x44534355),
    );
    canvas.drawOval(
      head,
      Paint()
        ..shader = RadialGradient(
          center: Alignment.topLeft,
          radius: 1.4,
          colors: [Color.lerp(skin, Colors.white, .21)!, skin],
        ).createShader(head),
    );
    final hair = Path()
      ..moveTo(25, 61)
      ..cubicTo(12, 3, 123, 1, 116, 57)
      ..quadraticBezierTo(78, 57, 69, 34)
      ..quadraticBezierTo(54, 53, 25, 61);
    canvas.drawPath(hair, ink);
    for (final x in [49.0, 91.0]) {
      canvas.drawOval(
        Rect.fromCenter(
          center: Offset(x, 73),
          width: 9,
          height: emotion == 'surprised' ? 15 : 10,
        ),
        ink,
      );
      final inward = x < 70 ? 1.0 : -1.0;
      final slope = emotion == 'angry'
          ? 7.0
          : emotion == 'sad'
          ? -5.0
          : 0.0;
      canvas.drawLine(
        Offset(x - inward * 9, emotion == 'surprised' ? 56 : 61),
        Offset(x + inward * 9, (emotion == 'surprised' ? 56 : 61) + slope),
        Paint()
          ..color = ink.color
          ..strokeWidth = 3
          ..strokeCap = StrokeCap.round,
      );
    }
    if (emotion == 'surprised') {
      canvas.drawOval(const Rect.fromLTWH(62, 94, 16, 19), ink);
    } else {
      final bend = emotion == 'happy'
          ? 120.0
          : emotion == 'sad'
          ? 84.0
          : 96.0;
      canvas.drawPath(
        Path()
          ..moveTo(54, 100)
          ..quadraticBezierTo(70, bend, 86, 100),
        Paint()
          ..color = ink.color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 4
          ..strokeCap = StrokeCap.round,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _FacePainter oldDelegate) =>
      emotion != oldDelegate.emotion || variant != oldDelegate.variant;
}

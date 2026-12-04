import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';

import '../events/event_queue.dart';
import '../events/queued_event.dart';
import '../l10n/gen/app_localizations.dart';
import 'activity_page.dart';
import 'color_blocks_page.dart';
import 'common.dart';
import 'safar_theme.dart';
import 'word_audio.dart';

const watchThePond = 'watch_the_pond';
const whichWord = 'which_word';

typedef PondTrial = ({bool target, bool distractor, int bucket});

List<PondTrial> pondTrials({required bool secondSet}) {
  final random = Random(secondSet ? 821 : 379);
  return [
    for (var bucket = 0; bucket < 2; bucket++) ...[
      for (final (index, target) in ([
        ...List.filled(15, true),
        ...List.filled(45, false),
      ]..shuffle(random)).indexed)
        (
          target: target,
          distractor: index % 10 == (secondSet ? 7 : 3),
          bucket: bucket,
        ),
    ],
  ];
}

enum _Picture {
  cat('🐈'),
  bat('🦇'),
  coat('🧥'),
  goat('🐐'),
  bear('🐻'),
  pear('🍐'),
  chair('🪑'),
  hair('💇'),
  light('💡'),
  kite('🪁');

  const _Picture(this.symbol);
  final String symbol;

  String label(AppLocalizations l10n) => switch (this) {
    cat => l10n.wordCat,
    bat => l10n.wordBat,
    coat => l10n.wordCoat,
    goat => l10n.wordGoat,
    bear => l10n.wordBear,
    pear => l10n.wordPear,
    chair => l10n.wordChair,
    hair => l10n.wordHair,
    light => l10n.wordLight,
    kite => l10n.wordKite,
  };
}

typedef _WordTrial = ({_Picture first, _Picture second, _Picture target});

final _wordTrials = <_WordTrial>[
  for (var round = 0; round < 4; round++)
    for (final (index, (first, second)) in const [
      (_Picture.cat, _Picture.bat),
      (_Picture.coat, _Picture.goat),
      (_Picture.bear, _Picture.pear),
      (_Picture.chair, _Picture.hair),
      (_Picture.light, _Picture.kite),
    ].indexed)
      (
        first: round.isOdd ? second : first,
        second: round.isOdd ? first : second,
        target: (round ~/ 2 + index).isEven ? first : second,
      ),
];

class AssessmentScreen extends StatefulWidget {
  const AssessmentScreen({
    super.key,
    required this.activity,
    required this.childId,
    required this.sessionId,
    required this.runId,
    required this.queue,
    this.dayIndex,
    this.playPrompt = playWord,
  });

  final String activity;
  final String childId;
  final String sessionId;
  final String runId;
  final EventQueue queue;
  final int? dayIndex;
  final Future<void> Function(String) playPrompt;

  @override
  State<AssessmentScreen> createState() => _AssessmentScreenState();
}

class _AssessmentScreenState extends State<AssessmentScreen>
    with WidgetsBindingObserver {
  late final _pond = pondTrials(secondSet: (widget.dayIndex ?? 0) >= 6);
  final _clock = Stopwatch();
  Timer? _timer;
  int _index = 0;
  int? _responseMs;
  int _promptGeneration = 0;
  bool _ready = true;
  bool _paused = false;
  bool _showing = false;
  bool _saving = false;
  bool _listening = false;
  bool _audioError = false;
  bool _foreground = true;
  QueuedEvent? _unsaved;
  String? _status;

  bool get _isPond => widget.activity == watchThePond;
  int get _count => _isPond ? _pond.length : _wordTrials.length;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _foreground = state == AppLifecycleState.resumed;
    if (_foreground || _status != null) return;
    _timer?.cancel();
    _clock.stop();
    _stopPrompt();
    setState(() {
      _paused = _paused || !_ready;
      _ready = true;
      _showing = false;
    });
  }

  void _showPond() {
    if (!_foreground) return;
    _responseMs = null;
    setState(() {
      _ready = false;
      _showing = true;
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_showing) return;
      _clock
        ..reset()
        ..start();
      _timer = Timer(const Duration(milliseconds: 1200), _finishPondTrial);
    });
  }

  void _finishPondTrial() {
    final trial = _pond[_index];
    _clock.stop();
    unawaited(
      _record('response', {
        'trial_type': trial.target ? 'target' : 'nontarget',
        'responded': _responseMs != null,
        'reaction_ms': _responseMs,
        'time_bucket': trial.bucket,
        'distractor': trial.distractor,
      }),
    );
  }

  Future<void> _listen() async {
    final generation = ++_promptGeneration;
    setState(() {
      _listening = true;
      _audioError = false;
      _showing = false;
    });
    try {
      await widget.playPrompt(_wordTrials[_index].target.name);
      if (!mounted || generation != _promptGeneration) return;
      setState(() => _showing = true);
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (!mounted || !_showing) return;
        _clock
          ..reset()
          ..start();
      });
    } on Object {
      if (mounted && generation == _promptGeneration) {
        setState(() => _audioError = true);
      }
    } finally {
      if (mounted && generation == _promptGeneration) {
        setState(() => _listening = false);
      }
    }
  }

  void _stopPrompt() {
    _promptGeneration++;
    if (_listening && widget.playPrompt == playWord) unawaited(stopWord());
    _listening = false;
  }

  void _choose(_Picture selected) {
    if (!_clock.isRunning || !_showing) return;
    _clock.stop();
    unawaited(
      _record('response', {
        'target': _wordTrials[_index].target.name,
        'selected': selected.name,
        'reaction_ms': _clock.elapsedMilliseconds,
      }),
    );
  }

  void _quit() {
    if (_unsaved != null) return;
    _timer?.cancel();
    _clock.stop();
    _stopPrompt();
    unawaited(_record('quit', {'trials_remaining': _count - _index}));
  }

  Future<void> _record(String type, Map<String, dynamic> payload) => _save(
    QueuedEvent.create(
      childId: widget.childId,
      sessionId: widget.sessionId,
      activityRunId: widget.runId,
      activity: widget.activity,
      eventType: type,
      payload: payload,
    ),
  );

  Future<void> _save(QueuedEvent event) async {
    setState(() {
      _showing = false;
      _unsaved = event;
      _saving = true;
    });
    try {
      await widget.queue.enqueue(event);
    } on Exception {
      if (mounted) setState(() => _saving = false);
      return;
    }
    if (!mounted) return;
    setState(() {
      _unsaved = null;
      _saving = false;
      if (event.eventType == 'quit') {
        _status = 'quit';
      } else if (++_index == _count) {
        _status = 'completed';
      }
    });
    if (_isPond && _status == null && _foreground && !_ready) {
      _timer = Timer(const Duration(milliseconds: 400), _showPond);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _clock.stop();
    _stopPrompt();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (popped, _) {
        if (popped) return;
        if (_status == null) {
          _quit();
        } else {
          Navigator.of(context).pop(_status);
        }
      },
      child: _status != null || _unsaved != null || _ready
          ? ActivityPage(
              title: switch (_status) {
                'completed' => l10n.gameComplete,
                'quit' => l10n.gameStopped,
                _ => _isPond ? l10n.activityPond : l10n.activityWhichWord,
              },
              icon: _status != null
                  ? Icons.check_rounded
                  : (_isPond ? Icons.water_rounded : Icons.menu_book_rounded),
              color: _isPond ? SafarColors.mint : SafarColors.lavender,
              children: [
                if (_status != null) ...[
                  Text(l10n.starsEffort, textAlign: TextAlign.center),
                  const SizedBox(height: 16),
                  BigButton(
                    label: l10n.todayBack,
                    onPressed: () => Navigator.of(context).pop(_status),
                  ),
                ] else if (_unsaved != null) ...[
                  if (_saving)
                    Center(
                      child: CircularProgressIndicator(
                        semanticsLabel: l10n.loadingLabel,
                      ),
                    )
                  else ...[
                    SafarNotice(l10n.starsStorageError, error: true),
                    const SizedBox(height: 12),
                    BigButton(
                      label: l10n.tryAgain,
                      onPressed: () => _save(_unsaved!),
                    ),
                  ],
                ] else ...[
                  if (_paused)
                    Text(l10n.gamePaused, textAlign: TextAlign.center),
                  Text(
                    _isPond ? l10n.pondInstructions : l10n.wordInstructions,
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 16),
                  BigButton(
                    key: const Key('assessment-start'),
                    label: _index == 0 && !_paused
                        ? l10n.starsReady
                        : l10n.todayContinue,
                    onPressed: _isPond
                        ? _showPond
                        : () => setState(() => _ready = false),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton(
                    key: const Key('assessment-stop'),
                    onPressed: _quit,
                    child: Text(l10n.starsStop),
                  ),
                ],
              ],
            )
          : Theme(
              data: SafarTheme.trial,
              child: Scaffold(
                appBar: AppBar(
                  title: Text(
                    _isPond ? l10n.activityPond : l10n.activityWhichWord,
                  ),
                  automaticallyImplyLeading: false,
                ),
                body: PageBody(
                  children: [
                    if (_isPond)
                      _pondStimulus(l10n)
                    else ...[
                      if (_audioError) Text(l10n.wordAudioError),
                      if (!_showing)
                        BigButton(
                          key: const Key('word-listen'),
                          label: l10n.wordListen,
                          busy: _listening,
                          onPressed: _listen,
                        )
                      else
                        _wordChoices(l10n),
                    ],
                    const SizedBox(height: 24),
                    OutlinedButton(
                      key: const Key('assessment-stop'),
                      onPressed: _quit,
                      child: Text(l10n.starsStop),
                    ),
                  ],
                ),
              ),
            ),
    );
  }

  Widget _pondStimulus(AppLocalizations l10n) {
    final trial = _pond[_index];
    return SizedBox(
      height: 160,
      child: !_showing
          ? Center(child: Text(l10n.starsWait))
          : Stack(
              alignment: Alignment.center,
              children: [
                FilledButton.tonal(
                  key: const Key('pond-stimulus'),
                  onPressed: () {
                    if (_clock.isRunning) {
                      _responseMs ??= _clock.elapsedMilliseconds;
                    }
                  },
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Text(
                      trial.target ? '🐟' : '🍃',
                      semanticsLabel: trial.target
                          ? l10n.pondFish
                          : l10n.pondLeaf,
                      style: const TextStyle(fontSize: 58),
                    ),
                  ),
                ),
                if (trial.distractor)
                  const PositionedDirectional(
                    end: 0,
                    top: 12,
                    child: ExcludeSemantics(
                      child: Icon(Icons.flutter_dash, size: 36),
                    ),
                  ),
              ],
            ),
    );
  }

  Widget _wordChoices(AppLocalizations l10n) {
    final trial = _wordTrials[_index];
    return Row(
      children: [
        for (final choice in [trial.first, trial.second])
          Expanded(
            child: Padding(
              padding: const EdgeInsets.all(4),
              child: FilledButton.tonal(
                key: Key('word-${choice.name}'),
                onPressed: () => _choose(choice),
                child: Text(
                  choice.symbol,
                  semanticsLabel: choice.label(l10n),
                  style: const TextStyle(fontSize: 52),
                ),
              ),
            ),
          ),
      ],
    );
  }
}

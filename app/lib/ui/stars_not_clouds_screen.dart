import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:uuid/uuid.dart';

import '../events/event_queue.dart';
import '../events/queued_event.dart';
import '../l10n/gen/app_localizations.dart';
import 'activity_page.dart';
import 'color_blocks_page.dart';
import 'common.dart';
import 'safar_theme.dart';

const starsNotClouds = 'stars_not_clouds';
const _starsTrialCount = 80;
const _uuid = Uuid();

List<String> newStarsTrialOrder() =>
    [for (var i = 0; i < _starsTrialCount; i++) i < 60 ? 'go' : 'nogo']
      ..shuffle(Random());

// The run UUID is the namespace, so a retry of a trial uses the same event ID.
String starsResponseId(String runId, int index) =>
    _uuid.v5(runId, '$starsNotClouds:response:$index');

String starsQuitId(String runId) => _uuid.v5(runId, '$starsNotClouds:quit');

class StarsNotCloudsScreen extends StatefulWidget {
  const StarsNotCloudsScreen({
    super.key,
    required this.childId,
    required this.sessionId,
    required this.runId,
    required this.ageBand,
    required this.queue,
    this.trialOrder,
    this.savedEventIds = const {},
  });

  final String childId;
  final String sessionId;
  final String runId;
  final String ageBand;
  final EventQueue queue;
  final List<String>? trialOrder;
  final Set<String> savedEventIds;

  @override
  State<StarsNotCloudsScreen> createState() => _StarsNotCloudsScreenState();
}

class _StarsNotCloudsScreenState extends State<StarsNotCloudsScreen>
    with WidgetsBindingObserver {
  static const _gap = Duration(milliseconds: 350);
  late final List<String> _trials;
  final _answered = <int>{};
  final _clock = Stopwatch();
  Timer? _timer;
  int _index = 0;
  bool _ready = true;
  bool _paused = false;
  bool _showing = false;
  bool _saving = false;
  bool _done = false;
  bool _foreground = true;
  bool _quitRequested = false;
  QueuedEvent? _unsaved;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _trials = widget.trialOrder ?? newStarsTrialOrder();
    if (widget.trialOrder != null) {
      for (var i = 0; i < _trials.length; i++) {
        if (widget.savedEventIds.contains(starsResponseId(widget.runId, i))) {
          _answered.add(i);
        }
      }
      _quitRequested = widget.savedEventIds.contains(starsQuitId(widget.runId));
      _nextUnanswered();
      _done = _quitRequested || _index == _trials.length;
    }
  }

  void _nextUnanswered() {
    while (_answered.contains(_index)) {
      _index++;
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _foreground = state == AppLifecycleState.resumed;
    if (!_foreground && !_done) {
      _timer?.cancel();
      _clock.stop();
      setState(() {
        _paused = _paused || !_ready;
        _ready = true;
        _showing = false;
      });
    }
  }

  void _showTrial() {
    if (!_foreground || _done) return;
    setState(() {
      _ready = false;
      _showing = true;
    });
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || !_showing) return;
      _clock
        ..reset()
        ..start();
      _timer = Timer(
        Duration(milliseconds: widget.ageBand == '5_7' ? 750 : 500),
        () => _respond(false),
      );
    });
  }

  QueuedEvent _event(
    String type,
    Map<String, dynamic> payload, {
    required String? eventId,
  }) => QueuedEvent.create(
    childId: widget.childId,
    sessionId: widget.sessionId,
    activityRunId: widget.runId,
    activity: starsNotClouds,
    eventType: type,
    payload: payload,
    eventId: eventId,
  );

  void _respond(bool tapped) {
    if (!_showing || !_clock.isRunning) return;
    _timer?.cancel();
    _clock.stop();
    _save(
      _event(
        'response',
        {
          'trial_type': _trials[_index],
          'responded': tapped,
          'reaction_ms': tapped ? _clock.elapsedMilliseconds : null,
        },
        eventId: widget.trialOrder == null
            ? null
            : starsResponseId(widget.runId, _index),
      ),
    );
  }

  void _quit() {
    if (_saving || _unsaved != null || _done) return;
    _timer?.cancel();
    _clock.stop();
    _save(
      _event('quit', {
        'trials_remaining': _trials.length - _answered.length,
      }, eventId: widget.trialOrder == null ? null : starsQuitId(widget.runId)),
    );
  }

  Future<void> _save(QueuedEvent event) async {
    setState(() {
      _showing = false;
      _saving = true;
      _unsaved = event;
    });
    try {
      await widget.queue.enqueue(event);
    } on Exception {
      if (mounted) setState(() => _saving = false);
      return;
    }
    if (!mounted) return;
    if (event.eventType == 'response') {
      _answered.add(_index);
      _nextUnanswered();
    } else {
      _quitRequested = true;
    }
    setState(() {
      _saving = false;
      _unsaved = null;
      _done = _quitRequested || _index == _trials.length;
    });
    if (!_done && _foreground && !_ready) _timer = Timer(_gap, _showTrial);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _timer?.cancel();
    _clock.stop();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final isStar = _index < _trials.length && _trials[_index] == 'go';
    final target = isStar ? l10n.starsStar : l10n.starsCloud;
    return Focus(
      autofocus: true,
      onKeyEvent: (_, event) {
        if (event is KeyDownEvent &&
            event.logicalKey == LogicalKeyboardKey.space &&
            _showing &&
            _clock.isRunning) {
          _respond(true);
          return KeyEventResult.handled;
        }
        return KeyEventResult.ignored;
      },
      child: _page(l10n, isStar, target),
    );
  }

  Widget _page(AppLocalizations l10n, bool isStar, String target) {
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (popped, _) {
        if (popped) return;
        if (_done) {
          _leave();
        } else {
          _quit();
        }
      },
      child: _done || (_ready && !_saving) || (_unsaved != null && !_saving)
          ? ActivityPage(
              title: _done
                  ? (_quitRequested ? l10n.gameStopped : l10n.gameComplete)
                  : l10n.starsTitle,
              icon: _done ? Icons.check_rounded : Icons.star_rounded,
              color: SafarColors.peach,
              children: [
                if (_done) ...[
                  Text(l10n.starsEffort, textAlign: TextAlign.center),
                  const SizedBox(height: 16),
                  BigButton(
                    key: const Key('stars-finish'),
                    label: l10n.todayBack,
                    onPressed: _leave,
                  ),
                ] else if (_unsaved != null) ...[
                  SafarNotice(l10n.starsStorageError, error: true),
                  const SizedBox(height: 12),
                  BigButton(
                    label: l10n.tryAgain,
                    onPressed: () => _save(_unsaved!),
                  ),
                ] else ...[
                  if (_paused)
                    Text(l10n.gamePaused, textAlign: TextAlign.center),
                  Text(l10n.starsInstructions, textAlign: TextAlign.center),
                  const SizedBox(height: 16),
                  BigButton(
                    key: const Key('stars-start'),
                    label: _answered.isEmpty && !_paused
                        ? l10n.starsReady
                        : l10n.todayContinue,
                    onPressed: _showTrial,
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton(
                    key: const Key('stars-stop'),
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
                  title: Text(l10n.starsTitle),
                  automaticallyImplyLeading: false,
                ),
                body: PageBody(
                  children: [
                    Center(
                      child: SizedBox(
                        width: 240,
                        height: 160,
                        child: _showing
                            ? FilledButton.tonal(
                                key: const Key('stars-target'),
                                onPressed: () => _respond(true),
                                child: Column(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    Icon(
                                      isStar ? Icons.star_rounded : Icons.cloud,
                                      size: 70,
                                    ),
                                    Semantics(
                                      liveRegion: true,
                                      child: Text(target),
                                    ),
                                  ],
                                ),
                              )
                            : Center(child: Text(l10n.starsWait)),
                      ),
                    ),
                    if (_unsaved == null) ...[
                      const SizedBox(height: 24),
                      OutlinedButton(
                        key: const Key('stars-stop'),
                        onPressed: _saving ? null : _quit,
                        child: Text(l10n.starsStop),
                      ),
                    ],
                  ],
                ),
              ),
            ),
    );
  }

  void _leave() =>
      Navigator.of(context).pop(_quitRequested ? 'quit' : 'completed');
}

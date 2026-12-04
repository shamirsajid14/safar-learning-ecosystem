import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../api/models.dart';
import '../events/queued_event.dart';
import '../l10n/gen/app_localizations.dart';
import '../play_start_store.dart';
import '../services.dart';
import 'assessment_screen.dart';
import 'color_blocks_page.dart';
import 'common.dart';
import 'queue_debug_screen.dart';
import 'safar_theme.dart';
import 'settings_screen.dart';
import 'stars_not_clouds_screen.dart';
import 'week1_progress_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.child});

  final ChildSummary child;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  static const _sessions = '/sessions';
  static const _runs = '/activity-runs';
  late Services _services;
  late PlayStartStore _starts;
  Future<TodaySchedule>? _schedule;
  Future<Week1Progress?>? _progress;
  (String, int?, String?, int?)? _scheduleIdentity;
  String? _sessionId;
  PlayStart? _runStart;
  final _done = <String>{};
  bool _busy = false;
  Object? _error;
  Timer? _retry;
  RunFinish? _pendingRun;
  QueuedEvent? _pendingEvent;
  bool _endingSession = false;
  int? _moodAfter;

  bool get _hasPending => _pendingRun != null || _endingSession;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _services = ServicesScope.of(context);
    _starts = PlayStartStore(_services.onboardingStore, widget.child.id);
    _schedule ??= _loadSchedule();
  }

  Future<TodaySchedule> _loadSchedule() async {
    _sessionId ??= await _starts.sessionId();
    _runStart = await _starts.pending(_runs);
    if (_pendingRun == null) {
      final finish = await _starts.pendingFinish();
      if (finish != null) {
        _pendingRun = finish.$1;
        _pendingEvent = finish.$2;
        if (mounted) _scheduleRetry();
      }
    }
    final schedule = await _services.api.today(widget.child.id);
    if (!mounted) return schedule;
    final identity = (
      schedule.phase,
      schedule.dayIndex,
      schedule.planId,
      schedule.recheckSequence,
    );
    if (identity != _scheduleIdentity) _done.clear();
    _scheduleIdentity = identity;
    _done.addAll(schedule.finishedActivities);
    _sessionId ??= schedule.resumableRun?.sessionId;
    _progress = schedule.dayIndex != null && _isGuardian
        ? _loadProgress()
        : null;
    return schedule;
  }

  bool get _isGuardian => _services.auth.user?.role == 'guardian';

  Future<Week1Progress?> _loadProgress() async {
    try {
      return await _services.api.week1Progress(widget.child.id);
    } on ApiException {
      // Today remains usable when the separate progress request fails.
      return null;
    }
  }

  void _reload() {
    _schedule = _loadSchedule();
  }

  Future<void> _startActivity(
    TodaySchedule schedule,
    String activity, {
    required bool skip,
  }) async {
    final queue = _services.queue;
    final version = activityVersions[activity];
    if (_busy || _hasPending || queue == null || version == null) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final offered = schedule.resumableRun;
      final pendingStart = _runStart;
      final String run;
      final List<String>? trialOrder;
      final savedEventIds = <String>{};
      if (pendingStart == null &&
          offered != null &&
          offered.activity == activity) {
        // Snapshot the queue before asking the server. An event removed by a
        // concurrent sync is then present in the snapshot, on the server, or both.
        final pending = await queue.store.pending(null);
        final latest = await _services.api.today(widget.child.id);
        if (!mounted) return;
        final resume = latest.resumableRun;
        if (resume == null || resume.runId != offered.runId) {
          _sessionId = resume?.sessionId;
          setState(_reload);
          return;
        }
        if (resume.version != version) {
          throw const FormatException('Unsupported resumable activity version');
        }
        run = resume.runId;
        _sessionId = resume.sessionId;
        await _starts.saveSession(resume.sessionId);
        trialOrder = resume.trialOrder;
        savedEventIds.addAll(resume.acceptedEventIds);
        for (final event in pending) {
          final body = event.body;
          if (body['child_id'] == widget.child.id &&
              body['session_id'] == resume.sessionId &&
              body['activity_run_id'] == resume.runId &&
              body['activity'] == activity &&
              body['activity_version'] == resume.version &&
              (body['event_type'] == 'response' ||
                  body['event_type'] == 'quit')) {
            savedEventIds.add(event.eventId);
          }
        }
      } else {
        if (_sessionId == null) {
          final pendingSession = await _starts.pending(_sessions);
          if (!mounted) return;
          final mood = pendingSession == null
              ? await _askMood(before: true)
              : null;
          if (!mounted) return;
          final start =
              pendingSession ??
              await _starts.prepare(_sessions, {
                'child_id': widget.child.id,
                'mood_before': ?mood,
              });
          final session = await _sendStart(_sessions, start);
          await _starts.saveSession(session);
          await _starts.clear(_sessions);
          _sessionId = session;
        }
        if (!mounted) return;
        final start =
            pendingStart ??
            await _starts.prepare(_runs, {
              'session_id': _sessionId,
              'activity': activity,
              'activity_version': version,
              'day_index': ?schedule.dayIndex,
              if (!skip &&
                  activity == starsNotClouds &&
                  schedule.phase == 'week1')
                'trial_order': newStarsTrialOrder(),
            }, skip: skip);
        _runStart = start;
        run = await _sendStart(_runs, start);
        _sessionId = start.body['session_id'] as String;
        trialOrder = (start.body['trial_order'] as List?)?.cast<String>();
        await _starts.clear(_runs);
        _runStart = null;
      }
      if (!mounted) return;
      final sessionId = _sessionId!;
      String? status;
      if (skip) {
        status = 'skipped';
        _pendingEvent = QueuedEvent.create(
          childId: widget.child.id,
          sessionId: sessionId,
          activityRunId: run,
          activity: activity,
          eventType: 'skip',
        );
      } else {
        status = await Navigator.of(context).push<String>(
          MaterialPageRoute(
            builder: (_) => activity == starsNotClouds
                ? StarsNotCloudsScreen(
                    childId: widget.child.id,
                    sessionId: sessionId,
                    runId: run,
                    ageBand: widget.child.ageBand,
                    queue: queue,
                    trialOrder: trialOrder,
                    savedEventIds: savedEventIds,
                  )
                : AssessmentScreen(
                    activity: activity,
                    childId: widget.child.id,
                    sessionId: sessionId,
                    runId: run,
                    queue: queue,
                    dayIndex:
                        (pendingStart?.body['day_index'] as int?) ??
                        schedule.dayIndex,
                  ),
          ),
        );
      }
      if (!mounted || status == null) return;
      final finish = (id: run, status: status, activity: activity);
      setState(() => _pendingRun = finish);
    } on Exception catch (e) {
      if (mounted) setState(() => _error = e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
    if (mounted && _pendingRun != null) await _flush();
  }

  Future<String> _sendStart(String endpoint, PlayStart start) async {
    try {
      final result = await _services.api.postJson(
        endpoint,
        start.body,
        idempotencyKey: start.key,
      );
      return result['id'] as String;
    } on ApiException catch (error) {
      if (const {400, 403, 404, 422}.contains(error.statusCode)) {
        await _starts.clear(endpoint);
        if (endpoint == _runs) _runStart = null;
      }
      rethrow;
    }
  }

  Future<void> _finishSession() async {
    if (_busy || _hasPending) return;
    setState(() => _busy = true);
    final mood = await _askMood(before: false);
    if (!mounted) return;
    setState(() {
      _moodAfter = mood;
      _endingSession = true;
      _busy = false;
    });
    await _flush();
  }

  Future<void> _flush({bool automatic = false}) async {
    if (!mounted || !_hasPending || _busy) return;
    final queue = _services.queue!;
    if (automatic && _pendingEvent == null && queue.pendingCount > 0) {
      _scheduleRetry();
      return; // Let the queue's own network backoff run.
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final run = _pendingRun;
      final event = _pendingEvent;
      // Save the finish even when the server is offline. If a skip still needs
      // enqueueing, retain its original UUID until it is on the device queue.
      if (run != null) await _starts.saveFinish(run, event);
      if (event != null) {
        await queue.enqueue(event);
        _pendingEvent = null;
        if (run != null) await _starts.saveFinish(run, null);
      }
      if (run != null) {
        // Finishing a run can trigger scoring. Deliver its evidence first.
        final outcome = await queue.syncNow();
        if (!outcome.ok || !mounted) return;
        await _services.api.endRun(run.id, run.status);
        await _starts.clearFinish();
        if (!mounted) return;
        _done.add(run.activity);
        _pendingRun = null;
        if (_scheduleIdentity?.$1 == 'recheck') _reload();
      }
      if (_endingSession) {
        await _services.api.endSession(_sessionId!, _moodAfter);
        await _starts.clearSession();
        if (!mounted) return;
        _sessionId = null;
        _endingSession = false;
        _reload();
      }
    } on Exception catch (e) {
      if (mounted) _error = e;
    } finally {
      if (mounted) {
        setState(() => _busy = false);
        if (_hasPending) _scheduleRetry();
      }
    }
  }

  void _scheduleRetry() {
    _retry?.cancel();
    _retry = Timer(const Duration(seconds: 4), () => _flush(automatic: true));
  }

  Future<int?> _askMood({required bool before}) {
    final l10n = AppLocalizations.of(context);
    final moods = [
      l10n.moodVeryLow,
      l10n.moodLow,
      l10n.moodOkay,
      l10n.moodGood,
      l10n.moodVeryGood,
    ];
    const icons = [
      Icons.sentiment_very_dissatisfied,
      Icons.sentiment_dissatisfied,
      Icons.sentiment_neutral,
      Icons.sentiment_satisfied,
      Icons.sentiment_very_satisfied,
    ];
    final values = widget.child.ageBand == '5_7' ? [-1, 1] : [-2, -1, 0, 1, 2];
    return showDialog<int>(
      context: context,
      builder: (context) => SimpleDialog(
        title: Text(before ? l10n.todayMoodBefore : l10n.todayMoodAfter),
        children: [
          for (final value in values)
            SimpleDialogOption(
              key: Key('mood-$value'),
              onPressed: () => Navigator.pop(context, value),
              child: ListTile(
                leading: Icon(icons[value + 2]),
                title: Text(moods[value + 2]),
              ),
            ),
          SimpleDialogOption(
            key: const Key('mood-skip'),
            onPressed: () => Navigator.pop(context),
            child: ListTile(title: Text(l10n.todayMoodSkip)),
          ),
        ],
      ),
    );
  }

  @override
  void dispose() {
    _retry?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return FutureBuilder<TodaySchedule>(
      future: _schedule,
      builder: (context, snapshot) => ColorBlocksPage(
        title: l10n.todayTitle,
        subtitle: Text(
          l10n.homePlaying(widget.child.name),
          key: const Key('signed-in'),
        ),
        details:
            snapshot.connectionState == ConnectionState.done && snapshot.hasData
            ? _scheduleHeading(l10n, snapshot.requireData)
            : null,
        body: Builder(
          builder: (context) => Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (snapshot.connectionState != ConnectionState.done)
                Center(
                  child: CircularProgressIndicator(
                    semanticsLabel: l10n.loadingLabel,
                  ),
                )
              else if (snapshot.hasError) ...[
                _notice(apiErrorMessage(l10n, snapshot.error!), error: true),
                const SizedBox(height: 8),
                FilledButton(
                  onPressed: () => setState(_reload),
                  child: Text(l10n.tryAgain),
                ),
              ] else
                ..._activities(l10n, snapshot.requireData),
              if (_busy)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 8),
                  child: LinearProgressIndicator(),
                ),
              if (_error case final error?)
                _notice(
                  error is ApiException && error.statusCode == 409
                      ? l10n.todayStartConflict
                      : apiErrorMessage(l10n, error),
                  error: true,
                ),
              if (_runStart case final start? when snapshot.hasData)
                FilledButton(
                  key: const Key('retry-start-run'),
                  onPressed: _busy
                      ? null
                      : () => _startActivity(
                          snapshot.requireData,
                          start.body['activity'] as String,
                          skip: start.skip,
                        ),
                  child: Text(l10n.tryAgain),
                ),
              if (_hasPending) ...[
                _notice(l10n.todaySaved),
                OutlinedButton(
                  key: const Key('retry-play-sync'),
                  onPressed: _busy ? null : _flush,
                  child: Text(l10n.tryAgain),
                ),
              ],
              if (_services.queue case final queue? when !_hasPending)
                SyncStatusPanel(queue: queue),
              if (_sessionId != null &&
                  _runStart == null &&
                  !_hasPending &&
                  (snapshot.data?.resumableRun == null ||
                      _done.contains(snapshot.data!.resumableRun!.activity)))
                FilledButton(
                  key: const Key('finish-session'),
                  onPressed: _busy ? null : _finishSession,
                  child: Text(l10n.todayFinish),
                ),
              const SizedBox(height: 12),
              Wrap(
                alignment: WrapAlignment.center,
                spacing: 12,
                runSpacing: 8,
                children: [
                  if (_isGuardian)
                    _footerButton(
                      icon: Icons.bar_chart_rounded,
                      label: l10n.viewProgress,
                      onPressed: () => openWeek1Progress(context, widget.child),
                    ),
                  _footerButton(
                    key: const Key('change-child'),
                    icon: Icons.person_rounded,
                    label: l10n.homeChangeChild,
                    onPressed: _services.children.stopPlaying,
                  ),
                ],
              ),
              Wrap(
                alignment: WrapAlignment.center,
                children: [
                  if (kDebugMode && _services.queue != null)
                    TextButton(
                      key: const Key('open-queue'),
                      onPressed: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) =>
                              QueueDebugScreen(childId: widget.child.id),
                        ),
                      ),
                      child: Text(l10n.debugOpenQueue),
                    ),
                  TextButton(
                    onPressed: _busy ? null : () => openSettings(context),
                    child: Text(l10n.settingsTitle),
                  ),
                  TextButton(
                    key: const Key('sign-out'),
                    onPressed: _busy ? null : _services.auth.signOut,
                    child: Text(l10n.signOut),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _footerButton({
    Key? key,
    required IconData icon,
    required String label,
    required VoidCallback onPressed,
  }) => FilledButton.icon(
    key: key,
    style: FilledButton.styleFrom(
      backgroundColor: SafarColors.sand,
      foregroundColor: SafarColors.navy,
    ),
    onPressed: _busy ? null : onPressed,
    icon: Icon(icon),
    label: Text(label),
  );

  Widget _notice(String message, {bool error = false}) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: SafarNotice(message, error: error),
  );

  Widget? _scheduleHeading(AppLocalizations l10n, TodaySchedule schedule) {
    final day = schedule.dayIndex;
    if (day == null) {
      final title = switch (schedule.phase) {
        'recheck' => l10n.todayRecheck,
        'plan' => l10n.todayPlan,
        _ => null,
      };
      return title == null ? null : _dayLabel(title);
    }
    return FutureBuilder<Week1Progress?>(
      future: _progress,
      builder: (context, snapshot) {
        final progress = snapshot.data;
        return Column(
          children: [
            _dayLabel(
              progress == null
                  ? l10n.week1Day(day)
                  : l10n.todayDayOfTotal(day, progress.totalDays),
            ),
            if (progress != null) ...[
              const SizedBox(height: 10),
              Wrap(
                alignment: WrapAlignment.center,
                spacing: 8,
                runSpacing: 6,
                children: [
                  for (var index = 1; index <= progress.totalDays; index++)
                    Semantics(
                      label:
                          '${l10n.week1Day(index)}. ${progress.completedDayIndices.contains(index) ? l10n.week1Complete : l10n.week1NotComplete}',
                      selected: index == day,
                      child: Container(
                        key: Key('today-day-$index'),
                        width: index == day ? 30 : 23,
                        height: 20,
                        decoration: BoxDecoration(
                          color: index == day
                              ? SafarColors.teal
                              : progress.completedDayIndices.contains(index)
                              ? SafarColors.mint
                              : SafarColors.sand,
                          borderRadius: BorderRadius.circular(12),
                          border: index == day
                              ? Border.all(color: SafarColors.navy, width: 2)
                              : null,
                        ),
                        child: progress.completedDayIndices.contains(index)
                            ? const Icon(
                                Icons.check_rounded,
                                size: 14,
                                color: SafarColors.navy,
                              )
                            : null,
                      ),
                    ),
                ],
              ),
            ],
          ],
        );
      },
    );
  }

  Widget _dayLabel(String title) => Builder(
    builder: (context) => Text(
      title,
      textAlign: TextAlign.center,
      style: Theme.of(context).textTheme.titleLarge,
    ),
  );

  List<Widget> _activities(AppLocalizations l10n, TodaySchedule schedule) {
    final resumable = schedule.resumableRun?.activity;
    final reoffers = [
      ...schedule.reoffer,
      if (resumable != null &&
          !schedule.activities.contains(resumable) &&
          !schedule.reoffer.contains(resumable))
        resumable,
    ];
    final firstAvailable =
        resumable ??
        [...schedule.activities, ...reoffers]
            .where(
              (activity) => !_done.contains(activity) && _playable(activity),
            )
            .firstOrNull;
    return [
      if (schedule.activities.isEmpty && reoffers.isEmpty)
        _notice(l10n.todayNoActivities),
      for (final activity in schedule.activities)
        _activity(l10n, schedule, activity, next: activity == firstAvailable),
      if (reoffers.isNotEmpty) ...[
        const SizedBox(height: 16),
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Semantics(header: true, child: _dayLabel(l10n.todayReoffers)),
        ),
        for (final activity in reoffers)
          _activity(l10n, schedule, activity, next: activity == firstAvailable),
      ],
    ];
  }

  bool _playable(String activity) =>
      _services.queue != null &&
      (activity == starsNotClouds ||
          activity == watchThePond ||
          activity == whichWord);

  Widget _activity(
    AppLocalizations l10n,
    TodaySchedule schedule,
    String activity, {
    required bool next,
  }) {
    final done = _done.contains(activity);
    final canResume = schedule.resumableRun?.activity == activity;
    final playable = _playable(activity);
    final enabled = !_busy && !_hasPending && _runStart == null;
    final (color, icon) = switch (activity) {
      'sensory_setup' => (SafarColors.mint, Icons.settings_rounded),
      starsNotClouds => (SafarColors.peach, Icons.star_rounded),
      whichWord => (SafarColors.lavender, Icons.menu_book_rounded),
      watchThePond => (SafarColors.mint, Icons.water_rounded),
      'copy_the_pattern' => (SafarColors.peach, Icons.category_rounded),
      'story_and_questions' ||
      'read_and_answer' ||
      'retell_the_story' => (SafarColors.lavender, Icons.auto_stories_rounded),
      'name_the_picture' => (SafarColors.peach, Icons.image_rounded),
      'speak_this_line' => (
        SafarColors.lavender,
        Icons.record_voice_over_rounded,
      ),
      _ => (SafarColors.mint, Icons.extension_rounded),
    };
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: _ActivityBlock(
        key: Key('activity-$activity'),
        color: color,
        icon: icon,
        title: _activityName(l10n, activity),
        status: done
            ? l10n.todayDone
            : playable
            ? null
            : l10n.todayPlaceholder,
        done: done,
        nextLabel: next && !done && playable ? l10n.todayNext : null,
        actions: [
          if (!done && playable)
            FilledButton(
              key: Key('play-$activity'),
              style: next || canResume
                  ? null
                  : FilledButton.styleFrom(
                      backgroundColor: SafarColors.ivory,
                      foregroundColor: SafarColors.navy,
                    ),
              onPressed: enabled
                  ? () => _startActivity(schedule, activity, skip: false)
                  : null,
              child: Text(canResume ? l10n.todayContinue : l10n.todayPlay),
            ),
          if (!done &&
              !canResume &&
              _services.queue != null &&
              activityVersions.containsKey(activity))
            TextButton(
              key: Key('skip-$activity'),
              onPressed: enabled
                  ? () => _startActivity(schedule, activity, skip: true)
                  : null,
              child: Text(l10n.todaySkip),
            ),
        ],
      ),
    );
  }
}

class _ActivityBlock extends StatelessWidget {
  const _ActivityBlock({
    super.key,
    required this.color,
    required this.icon,
    required this.title,
    required this.status,
    required this.done,
    required this.actions,
    this.nextLabel,
  });

  final Color color;
  final IconData icon;
  final String title;
  final String? status;
  final bool done;
  final List<Widget> actions;
  final String? nextLabel;

  @override
  Widget build(BuildContext context) {
    final type = Theme.of(context).textTheme;
    return Material(
      color: color,
      borderRadius: BorderRadius.circular(26),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
        child: LayoutBuilder(
          builder: (context, constraints) {
            final largeText = MediaQuery.textScalerOf(context).scale(16) > 20;
            final stacked = constraints.maxWidth < 530 || largeText;
            final glyphSize = stacked ? 38.0 : 55.0;
            final content = Row(
              children: [
                Icon(icon, color: SafarColors.navy, size: glyphSize),
                Container(
                  margin: const EdgeInsets.symmetric(horizontal: 14),
                  width: 3,
                  height: glyphSize,
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(4),
                    color: SafarColors.navy.withValues(alpha: .30),
                  ),
                ),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (nextLabel case final label?)
                        Text(label, style: type.labelLarge),
                      Text(
                        title,
                        style: stacked ? type.titleLarge : type.headlineSmall,
                      ),
                      if (status case final status?)
                        Row(
                          children: [
                            if (done) ...[
                              const Icon(Icons.check_rounded, size: 18),
                              const SizedBox(width: 6),
                            ],
                            Flexible(
                              child: Text(status, style: type.bodyMedium),
                            ),
                          ],
                        ),
                    ],
                  ),
                ),
              ],
            );
            if (actions.isEmpty) {
              return ConstrainedBox(
                constraints: const BoxConstraints(minHeight: 72),
                child: content,
              );
            }
            final buttons = Wrap(
              alignment: WrapAlignment.end,
              spacing: 4,
              runSpacing: 4,
              children: actions,
            );
            if (stacked) {
              return Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [content, const SizedBox(height: 8), buttons],
              );
            }
            return ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 72),
              child: Row(
                children: [
                  Expanded(flex: 3, child: content),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 2,
                    child: Align(
                      alignment: AlignmentDirectional.centerEnd,
                      child: buttons,
                    ),
                  ),
                ],
              ),
            );
          },
        ),
      ),
    );
  }
}

String _activityName(AppLocalizations l10n, String key) => switch (key) {
  starsNotClouds => l10n.starsTitle,
  'sensory_setup' => l10n.activitySensory,
  'which_word' => l10n.activityWhichWord,
  'watch_the_pond' => l10n.activityPond,
  'follow_instructions' => l10n.activityFollow,
  'copy_the_pattern' => l10n.activityCopy,
  'story_and_questions' => l10n.activityStory,
  'read_and_answer' => l10n.activityRead,
  'speak_this_line' => l10n.activitySpeak,
  'name_the_picture' => l10n.activityPicture,
  'retell_the_story' => l10n.activityRetell,
  'how_does_she_feel' => l10n.activityFeel,
  'what_would_you_do' => l10n.activityWhat,
  'oops_try_again' => l10n.activityOops,
  'level_choice' => l10n.activityLevel,
  'about_me' => l10n.activityAbout,
  _ => key.replaceAll('_', ' '),
};

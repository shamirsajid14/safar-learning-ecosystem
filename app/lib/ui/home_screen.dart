import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../api/models.dart';
import '../events/queued_event.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'common.dart';
import 'queue_debug_screen.dart';
import 'stars_not_clouds_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.child});

  final ChildSummary child;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late Services _services;
  Future<TodaySchedule>? _schedule;
  int? _currentWeek1Day;
  String? _sessionId;
  final _done = <String>{};
  bool _busy = false;
  Object? _error;
  Timer? _retry;
  ({String id, String status, String activity})? _pendingRun;
  QueuedEvent? _pendingEvent;
  bool _endingSession = false;
  int? _moodAfter;

  bool get _hasPending => _pendingRun != null || _endingSession;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _services = ServicesScope.of(context);
    _schedule ??= _loadSchedule();
  }

  Future<TodaySchedule> _loadSchedule() async {
    final schedule = await _services.api.today(widget.child.id);
    if (!mounted) return schedule;
    final day = schedule.phase == 'week1' ? schedule.dayIndex : null;
    if (day == null || day != _currentWeek1Day) _done.clear();
    _currentWeek1Day = day;
    _done.addAll(schedule.finishedActivities);
    _sessionId ??= schedule.resumableRun?.sessionId;
    return schedule;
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
      final String run;
      final List<String>? trialOrder;
      final savedEventIds = <String>{};
      if (offered != null && offered.activity == activity) {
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
          final mood = await _askMood(before: true);
          if (!mounted) return;
          _sessionId = await _services.api.startSession(widget.child.id, mood);
        }
        if (!mounted) return;
        trialOrder =
            !skip && activity == starsNotClouds && schedule.phase == 'week1'
            ? newStarsTrialOrder()
            : null;
        run = await _services.api.startRun(
          sessionId: _sessionId!,
          activity: activity,
          version: version,
          dayIndex: schedule.dayIndex,
          trialOrder: trialOrder,
        );
      }
      if (!mounted) return;
      final sessionId = _sessionId!;
      String? status;
      if (skip) {
        status = 'skipped';
        if (activity == starsNotClouds) {
          _pendingEvent = QueuedEvent.create(
            childId: widget.child.id,
            sessionId: sessionId,
            activityRunId: run,
            activity: activity,
            eventType: 'skip',
          );
        }
      } else {
        status = await Navigator.of(context).push<String>(
          MaterialPageRoute(
            builder: (_) => StarsNotCloudsScreen(
              childId: widget.child.id,
              sessionId: sessionId,
              runId: run,
              ageBand: widget.child.ageBand,
              queue: queue,
              trialOrder: trialOrder,
              savedEventIds: savedEventIds,
            ),
          ),
        );
      }
      if (!mounted || status == null) return;
      setState(
        () => _pendingRun = (id: run, status: status!, activity: activity),
      );
    } on Exception catch (e) {
      if (mounted) setState(() => _error = e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
    if (mounted && _pendingRun != null) await _flush();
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
      final event = _pendingEvent;
      if (event != null) {
        await queue.enqueue(event);
        _pendingEvent = null;
      }
      final run = _pendingRun;
      if (run != null) {
        // Finishing a run can trigger scoring. Deliver its evidence first.
        final outcome = await queue.syncNow();
        if (!outcome.ok || !mounted) return;
        await _services.api.endRun(run.id, run.status);
        if (!mounted) return;
        _done.add(run.activity);
        _pendingRun = null;
      }
      if (_endingSession) {
        await _services.api.endSession(_sessionId!, _moodAfter);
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
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.todayTitle),
        actions: const [LanguageSwitch()],
      ),
      body: FutureBuilder<TodaySchedule>(
        future: _schedule,
        builder: (context, snapshot) => PageBody(
          children: [
            Text(
              l10n.homePlaying(widget.child.name),
              key: const Key('signed-in'),
              style: Theme.of(context).textTheme.headlineSmall,
            ),
            const SizedBox(height: 16),
            if (snapshot.connectionState != ConnectionState.done)
              const Center(child: CircularProgressIndicator())
            else if (snapshot.hasError) ...[
              Text(apiErrorMessage(l10n, snapshot.error!)),
              BigButton(
                label: l10n.tryAgain,
                onPressed: () => setState(_reload),
              ),
            ] else
              ..._activities(l10n, snapshot.requireData),
            if (_busy) const LinearProgressIndicator(),
            if (_error != null) Text(apiErrorMessage(l10n, _error!)),
            if (_hasPending) ...[
              Semantics(liveRegion: true, child: Text(l10n.todaySaved)),
              OutlinedButton(
                key: const Key('retry-play-sync'),
                onPressed: _busy ? null : _flush,
                child: Text(l10n.tryAgain),
              ),
            ],
            if (_sessionId != null &&
                !_hasPending &&
                (snapshot.data?.resumableRun == null ||
                    _done.contains(snapshot.data!.resumableRun!.activity)))
              BigButton(
                key: const Key('finish-session'),
                label: l10n.todayFinish,
                onPressed: _busy ? null : _finishSession,
              ),
            const SizedBox(height: 16),
            OutlinedButton(
              key: const Key('change-child'),
              onPressed: _busy ? null : _services.children.stopPlaying,
              child: Text(l10n.homeChangeChild),
            ),
            if (kDebugMode && _services.queue != null)
              OutlinedButton(
                key: const Key('open-queue'),
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => QueueDebugScreen(childId: widget.child.id),
                  ),
                ),
                child: Text(l10n.debugOpenQueue),
              ),
            TextButton(
              key: const Key('sign-out'),
              onPressed: _busy ? null : _services.auth.signOut,
              child: Text(l10n.signOut),
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _activities(AppLocalizations l10n, TodaySchedule schedule) {
    final resumable = schedule.resumableRun?.activity;
    final reoffers = [
      ...schedule.reoffer,
      if (resumable != null &&
          !schedule.activities.contains(resumable) &&
          !schedule.reoffer.contains(resumable))
        resumable,
    ];
    return [
      if (schedule.dayIndex case final day?)
        Text(l10n.week1Day(day), style: Theme.of(context).textTheme.titleLarge)
      else if (schedule.phase == 'recheck')
        Text(l10n.todayRecheck),
      if (schedule.activities.isEmpty) Text(l10n.todayNoActivities),
      for (final activity in schedule.activities)
        _activity(l10n, schedule, activity),
      if (reoffers.isNotEmpty) ...[
        const SizedBox(height: 16),
        Text(l10n.todayReoffers, style: Theme.of(context).textTheme.titleLarge),
        for (final activity in reoffers) _activity(l10n, schedule, activity),
      ],
    ];
  }

  Widget _activity(
    AppLocalizations l10n,
    TodaySchedule schedule,
    String activity,
  ) {
    final done = _done.contains(activity);
    final canResume = schedule.resumableRun?.activity == activity;
    final playable = activity == starsNotClouds && _services.queue != null;
    final enabled = !_busy && !_hasPending;
    return Card(
      key: Key('activity-$activity'),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              _activityName(l10n, activity),
              style: Theme.of(context).textTheme.titleMedium,
            ),
            if (done)
              Text(l10n.todayDone)
            else ...[
              if (playable)
                BigButton(
                  key: Key('play-$activity'),
                  label: canResume ? l10n.todayContinue : l10n.todayPlay,
                  onPressed: enabled
                      ? () => _startActivity(schedule, activity, skip: false)
                      : null,
                )
              else
                Text(l10n.todayPlaceholder),
              if (!canResume &&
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
          ],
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

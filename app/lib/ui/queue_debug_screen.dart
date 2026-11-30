import 'package:flutter/material.dart';
import 'package:uuid/uuid.dart';

import '../events/queued_event.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'common.dart';

/// Debug builds only: queue length, last sync result, and a way to queue test events
/// for a child so the sync path can be checked against a local backend.
class QueueDebugScreen extends StatefulWidget {
  const QueueDebugScreen({super.key, this.childId});

  /// Pre-fills the child the test events belong to.
  final String? childId;

  @override
  State<QueueDebugScreen> createState() => _QueueDebugScreenState();
}

class _QueueDebugScreenState extends State<QueueDebugScreen> {
  late final _childId = TextEditingController(text: widget.childId ?? '');
  bool _syncing = false;

  @override
  void dispose() {
    _childId.dispose();
    super.dispose();
  }

  bool get _childIdValid => Uuid.isValidUUID(fromString: _childId.text.trim());

  Future<void> _addTestEvents() async {
    final queue = ServicesScope.of(context).queue!;
    const uuid = Uuid();
    final sessionId = uuid.v4();
    final runId = uuid.v4();
    // Test data only: three stars_not_clouds v2 trials (docs/activity-signal-map.md).
    final trials = [
      {'trial_type': 'go', 'responded': true, 'reaction_ms': 512},
      {'trial_type': 'nogo', 'responded': false, 'reaction_ms': null},
      {'trial_type': 'go', 'responded': true, 'reaction_ms': 478},
    ];
    for (final payload in trials) {
      await queue.enqueue(
        QueuedEvent.create(
          childId: _childId.text.trim(),
          sessionId: sessionId,
          activityRunId: runId,
          activity: 'stars_not_clouds',
          eventType: 'response',
          payload: payload,
        ),
      );
    }
  }

  Future<void> _syncNow() async {
    setState(() => _syncing = true);
    try {
      await ServicesScope.of(context).queue!.syncNow();
    } finally {
      if (mounted) setState(() => _syncing = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final queue = ServicesScope.of(context).queue!;
    return Scaffold(
      appBar: AppBar(title: Text(l10n.debugQueueTitle)),
      body: ListenableBuilder(
        listenable: queue,
        builder: (context, _) {
          final last = queue.lastSync;
          return PageBody(
            children: [
              Text(
                l10n.debugQueuePending(queue.pendingCount),
                key: const Key('queue-pending'),
                style: Theme.of(context).textTheme.titleLarge,
              ),
              Text(
                l10n.debugQueueParked(queue.parkedCount),
                key: const Key('queue-parked'),
                style: Theme.of(context).textTheme.titleLarge,
              ),
              const SizedBox(height: 8),
              Text(
                l10n.debugLastSync(
                  last == null
                      ? l10n.debugNever
                      : ltrIsolate(
                          '${TimeOfDay.fromDateTime(last.at).format(context)} '
                          '$last',
                        ),
                ),
                key: const Key('queue-last-sync'),
              ),
              const SizedBox(height: 24),
              BigButton(
                key: const Key('sync-now'),
                label: l10n.debugSyncNow,
                busy: _syncing,
                onPressed: _syncNow,
              ),
              const SizedBox(height: 32),
              TextField(
                key: const Key('debug-child-id'),
                controller: _childId,
                textDirection: TextDirection.ltr,
                decoration: InputDecoration(
                  border: const OutlineInputBorder(),
                  labelText: l10n.debugChildId,
                ),
                onChanged: (_) => setState(() {}),
              ),
              const SizedBox(height: 16),
              OutlinedButton(
                key: const Key('add-test-events'),
                style: OutlinedButton.styleFrom(
                  minimumSize: const Size.fromHeight(64),
                ),
                onPressed: _childIdValid ? _addTestEvents : null,
                child: Text(l10n.debugAddTestEvents),
              ),
            ],
          );
        },
      ),
    );
  }
}

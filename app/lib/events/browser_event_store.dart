import 'dart:convert';
import 'dart:math';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'event_store.dart';
import 'queued_event.dart';

/// Browser-backed storage for the same queue used by the tablet.
class BrowserEventStore implements EventStorage {
  @override
  Future<void> purgeChildren(Set<String> ids) async {
    if (ids.isEmpty) return;
    for (final entry in (await _storage.readAll()).entries) {
      if (!entry.key.startsWith(_prefix)) continue;
      final row = jsonDecode(entry.value) as Map;
      if (ids.contains((row['body'] as Map)['child_id'])) {
        await _storage.delete(key: entry.key);
      }
    }
  }

  BrowserEventStore([
    this._storage = const FlutterSecureStorage(
      webOptions: WebOptions(publicKey: 'SafarEventQueue'),
    ),
  ]);

  static const _prefix = 'safar.event.';
  final FlutterSecureStorage _storage;
  var _sequence = 0;

  String _key(String id) => '$_prefix$id';

  Future<Map<String, dynamic>?> _row(String id) async {
    final raw = await _storage.read(key: _key(id));
    return raw == null ? null : jsonDecode(raw) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> _rows(String status) async {
    final entries = await _storage.readAll();
    return [
      for (final entry in entries.entries)
        if (entry.key.startsWith(_prefix))
          jsonDecode(entry.value) as Map<String, dynamic>,
    ].where((row) => row['status'] == status).toList();
  }

  Future<void> _write(String id, Map<String, dynamic> row) =>
      _storage.write(key: _key(id), value: jsonEncode(row));

  @override
  Future<void> add(QueuedEvent event) async {
    if (await _row(event.eventId) != null) return;
    _sequence = max(_sequence + 1, DateTime.now().microsecondsSinceEpoch);
    await _write(event.eventId, {
      'seq': _sequence,
      'body': event.toJson(),
      'status': EventStore.statusPending,
      'attempts': 0,
    });
  }

  @override
  Future<List<StoredEvent>> pending(int? limit) async {
    final rows = await _rows(EventStore.statusPending);
    rows.sort((a, b) => (a['seq'] as int).compareTo(b['seq'] as int));
    return [
      for (final row in rows.take(limit ?? rows.length))
        StoredEvent(
          seq: row['seq'] as int,
          eventId: (row['body'] as Map)['event_id'] as String,
          body: row['body'] as Map<String, dynamic>,
        ),
    ];
  }

  @override
  Future<void> removeDelivered(Iterable<String> eventIds) async {
    for (final id in eventIds) {
      await _storage.delete(key: _key(id));
    }
  }

  @override
  Future<void> park(String eventId, String reason) async {
    final row = await _row(eventId);
    if (row == null) return;
    row['status'] = EventStore.statusParked;
    row['last_error'] = reason;
    await _write(eventId, row);
  }

  @override
  Future<void> recordFailedAttempt(
    Iterable<String> eventIds,
    String reason,
  ) async {
    for (final id in eventIds) {
      final row = await _row(id);
      if (row == null) continue;
      row['attempts'] = (row['attempts'] as int) + 1;
      row['last_error'] = reason;
      await _write(id, row);
    }
  }

  @override
  Future<int> count(String status) async => (await _rows(status)).length;

  @override
  Future<int> parkedCountForRun(String runId) async =>
      (await _rows(EventStore.statusParked))
          .where((row) => (row['body'] as Map)['activity_run_id'] == runId)
          .length;

  @override
  Future<int> attemptsFor(String eventId) async =>
      (await _row(eventId))?['attempts'] as int? ?? 0;

  @override
  Future<void> close() async {}
}

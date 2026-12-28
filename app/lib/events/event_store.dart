import 'dart:convert';

import 'package:sqflite/sqflite.dart';

import 'queued_event.dart';

abstract interface class EventStorage {
  Future<void> purgeChildren(Set<String> ids);
  Future<void> close();
  Future<void> add(QueuedEvent event);
  Future<List<StoredEvent>> pending(int? limit);
  Future<void> removeDelivered(Iterable<String> eventIds);
  Future<void> park(String eventId, String reason);
  Future<void> recordFailedAttempt(Iterable<String> eventIds, String reason);
  Future<int> count(String status);
  Future<int> parkedCountForRun(String runId);
  Future<int> attemptsFor(String eventId);
}

/// An event as stored on the device.
class StoredEvent {
  const StoredEvent({
    required this.seq,
    required this.eventId,
    required this.body,
  });

  final int seq;
  final String eventId;

  /// The wire JSON, exactly as it will be sent.
  final Map<String, dynamic> body;
}

/// The on-device event queue (SQLite via sqflite).
///
/// Rows are written before anything is sent and are only deleted once the server has
/// answered for them (accepted or duplicate). Events the server refuses are kept with
/// status `parked`, never deleted, so nothing a child did is ever lost on the device.
class EventStore implements EventStorage {
  @override
  Future<void> purgeChildren(Set<String> ids) async {
    if (ids.isEmpty) return;
    await _db.transaction((txn) async {
      final rows = await txn.query(_table, columns: ['seq', 'body']);
      final batch = txn.batch();
      for (final row in rows) {
        final body = jsonDecode(row['body'] as String) as Map;
        if (ids.contains(body['child_id'])) {
          batch.delete(_table, where: 'seq = ?', whereArgs: [row['seq']]);
        }
      }
      await batch.commit(noResult: true);
    });
  }

  EventStore._(this._db);

  final Database _db;

  static const _table = 'event_queue';
  static const statusPending = 'pending';
  static const statusParked = 'parked';

  /// Opens (or creates) the queue at [path]. Pass [factory] in tests
  /// (`databaseFactoryFfi`); the app uses sqflite's default factory.
  static Future<EventStore> open(
    String path, {
    DatabaseFactory? factory,
  }) async {
    final f = factory ?? databaseFactory;
    final db = await f.openDatabase(
      path,
      options: OpenDatabaseOptions(
        version: 1,
        onCreate: (db, version) async {
          await db.execute('''
            CREATE TABLE $_table (
              seq INTEGER PRIMARY KEY AUTOINCREMENT,
              event_id TEXT NOT NULL UNIQUE,
              body TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT '$statusPending',
              attempts INTEGER NOT NULL DEFAULT 0,
              created_at TEXT NOT NULL,
              last_error TEXT
            )
          ''');
          await db.execute(
            'CREATE INDEX event_queue_status_seq ON $_table (status, seq)',
          );
        },
      ),
    );
    return EventStore._(db);
  }

  @override
  Future<void> close() => _db.close();

  /// Stores [event]. Storing the same `event_id` twice is a no-op.
  @override
  Future<void> add(QueuedEvent event) async {
    await _db.insert(_table, {
      'event_id': event.eventId,
      'body': jsonEncode(event.toJson()),
      'status': statusPending,
      'created_at': DateTime.now().toUtc().toIso8601String(),
    }, conflictAlgorithm: ConflictAlgorithm.ignore);
  }

  /// Pending events in device order, optionally limited to the oldest [limit].
  @override
  Future<List<StoredEvent>> pending(int? limit) async {
    final rows = await _db.query(
      _table,
      columns: ['seq', 'event_id', 'body'],
      where: 'status = ?',
      whereArgs: [statusPending],
      orderBy: 'seq',
      limit: limit,
    );
    return [
      for (final r in rows)
        StoredEvent(
          seq: r['seq'] as int,
          eventId: r['event_id'] as String,
          body: jsonDecode(r['body'] as String) as Map<String, dynamic>,
        ),
    ];
  }

  /// The server has these events (accepted or duplicate).
  @override
  Future<void> removeDelivered(Iterable<String> eventIds) async {
    final ids = eventIds.toList();
    if (ids.isEmpty) return;
    await _db.delete(
      _table,
      where: 'event_id IN (${List.filled(ids.length, '?').join(',')})',
      whereArgs: ids,
    );
  }

  /// The server refused this event. It stays on the device.
  @override
  Future<void> park(String eventId, String reason) async {
    await _db.update(
      _table,
      {'status': statusParked, 'last_error': reason},
      where: 'event_id = ?',
      whereArgs: [eventId],
    );
  }

  /// A send attempt failed without an answer for these events; they stay pending.
  @override
  Future<void> recordFailedAttempt(
    Iterable<String> eventIds,
    String reason,
  ) async {
    final ids = eventIds.toList();
    if (ids.isEmpty) return;
    await _db.rawUpdate(
      'UPDATE $_table SET attempts = attempts + 1, last_error = ? '
      'WHERE event_id IN (${List.filled(ids.length, '?').join(',')})',
      [reason, ...ids],
    );
  }

  @override
  Future<int> count(String status) async {
    final result = await _db.rawQuery(
      'SELECT COUNT(*) AS n FROM $_table WHERE status = ?',
      [status],
    );
    return result.first['n'] as int;
  }

  @override
  Future<int> parkedCountForRun(String runId) async {
    final rows = await _db.query(
      _table,
      columns: ['body'],
      where: 'status = ?',
      whereArgs: [statusParked],
    );
    return rows.where((row) {
      final body = jsonDecode(row['body'] as String) as Map<String, dynamic>;
      return body['activity_run_id'] == runId;
    }).length;
  }

  @override
  Future<int> attemptsFor(String eventId) async {
    final rows = await _db.query(
      _table,
      columns: ['attempts'],
      where: 'event_id = ?',
      whereArgs: [eventId],
    );
    return rows.isEmpty ? 0 : rows.first['attempts'] as int;
  }
}

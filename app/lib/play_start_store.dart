import 'dart:convert';

import 'package:uuid/uuid.dart';

import 'events/queued_event.dart';
import 'onboarding/onboarding_store.dart';

typedef RunFinish = ({String id, String status, String activity});

/// Holds one unfinished start per endpoint and child. The body is stored with
/// the key so a retry cannot change the mood, day or randomized trial order.
class PlayStartStore {
  PlayStartStore(this.storage, this.childId);

  final OnboardingStore storage;
  final String childId;

  String _key(String name) => 'safar.play.$childId.$name';

  Future<String?> sessionId() => storage.read(_key('active-session'));

  Future<void> saveSession(String id) =>
      storage.write(_key('active-session'), id);

  Future<void> clearSession() => storage.delete(_key('active-session'));

  Future<PlayStart?> pending(String endpoint) async {
    final saved = await storage.read(_key(endpoint));
    if (saved == null) return null;
    final json = jsonDecode(saved) as Map<String, dynamic>;
    return PlayStart(
      json['key'] as String,
      json['body'] as Map<String, dynamic>,
      skip: json['skip'] as bool,
    );
  }

  Future<PlayStart> prepare(
    String endpoint,
    Map<String, dynamic> body, {
    bool skip = false,
  }) async {
    final existing = await pending(endpoint);
    if (existing != null) return existing;
    final key = const Uuid().v4();
    await storage.write(
      _key(endpoint),
      jsonEncode({'key': key, 'body': body, 'skip': skip}),
    );
    return PlayStart(key, body, skip: skip);
  }

  Future<void> clear(String endpoint) => storage.delete(_key(endpoint));

  Future<(RunFinish, QueuedEvent?)?> pendingFinish() async {
    final saved = await storage.read(_key('finish-run'));
    if (saved == null) return null;
    final json = jsonDecode(saved) as Map<String, dynamic>;
    final event = json['event'] as Map<String, dynamic>?;
    return (
      (
        id: json['id'] as String,
        status: json['status'] as String,
        activity: json['activity'] as String,
      ),
      event == null ? null : QueuedEvent.fromJson(event),
    );
  }

  Future<void> saveFinish(RunFinish run, QueuedEvent? event) => storage.write(
    _key('finish-run'),
    jsonEncode({
      'id': run.id,
      'status': run.status,
      'activity': run.activity,
      'event': event?.toJson(),
    }),
  );

  Future<void> clearFinish() => storage.delete(_key('finish-run'));
}

class PlayStart {
  const PlayStart(this.key, this.body, {required this.skip});

  final String key;
  final Map<String, dynamic> body;
  final bool skip;
}

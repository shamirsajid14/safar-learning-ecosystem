import 'package:uuid/uuid.dart';

/// Event types the backend accepts (`EventType` in backend/app/schemas/events.py).
const eventTypes = <String>{
  'stimulus_shown',
  'tap',
  'response',
  'audio_captured',
  'skip',
  'quit',
  'retry',
  'hint',
  'mood',
  'setting_changed',
  'complete',
};

/// Activity keys the app may log (`REGISTERED_ACTIVITIES` in the backend, minus the
/// server-only `tutor_confidence`). docs/activity-signal-map.md documents each payload.
const appActivities = <String>{
  'stars_not_clouds',
  'watch_the_pond',
  'wait_for_the_bell',
  'follow_instructions',
  'copy_the_pattern',
  'story_and_questions',
  'read_and_answer',
  'speak_this_line',
  'name_the_picture',
  'which_word',
  'retell_the_story',
  'chat_with_a_character',
  'how_does_she_feel',
  'what_would_you_do',
  'about_me',
  'oops_try_again',
  'level_choice',
  'sensory_setup',
};

const _uuid = Uuid();

/// One event in the shared event schema v0 (PROJECT.md §6).
///
/// The `event_id` is made here, on the tablet, the moment the event happens, so a
/// re-send after a lost response is de-duplicated by the server. There is no `source`
/// field: the server marks every app event as `game` itself.
class QueuedEvent {
  const QueuedEvent({
    required this.eventId,
    required this.childId,
    required this.sessionId,
    required this.activityRunId,
    required this.activity,
    required this.activityVersion,
    required this.eventType,
    required this.tsClient,
    required this.payload,
  });

  factory QueuedEvent.create({
    required String childId,
    required String sessionId,
    required String activityRunId,
    required String activity,
    required String activityVersion,
    required String eventType,
    Map<String, dynamic> payload = const {},
    DateTime? at,
  }) {
    if (!appActivities.contains(activity)) {
      throw ArgumentError.value(
        activity,
        'activity',
        'not a registered activity',
      );
    }
    if (!eventTypes.contains(eventType)) {
      throw ArgumentError.value(eventType, 'eventType', 'not an event type');
    }
    return QueuedEvent(
      eventId: _uuid.v4(),
      childId: childId,
      sessionId: sessionId,
      activityRunId: activityRunId,
      activity: activity,
      activityVersion: activityVersion,
      eventType: eventType,
      tsClient: (at ?? DateTime.now()).toUtc(),
      payload: payload,
    );
  }

  final String eventId;
  final String childId;
  final String sessionId;
  final String activityRunId;
  final String activity;
  final String activityVersion;
  final String eventType;
  final DateTime tsClient;
  final Map<String, dynamic> payload;

  /// The exact wire shape for `POST /events/batch`.
  Map<String, dynamic> toJson() => {
    'event_id': eventId,
    'child_id': childId,
    'session_id': sessionId,
    'activity_run_id': activityRunId,
    'activity': activity,
    'activity_version': activityVersion,
    'event_type': eventType,
    'ts_client': tsClient.toIso8601String(),
    'payload': payload,
  };

  factory QueuedEvent.fromJson(Map<String, dynamic> json) => QueuedEvent(
    eventId: json['event_id'] as String,
    childId: json['child_id'] as String,
    sessionId: json['session_id'] as String,
    activityRunId: json['activity_run_id'] as String,
    activity: json['activity'] as String,
    activityVersion: json['activity_version'] as String,
    eventType: json['event_type'] as String,
    tsClient: DateTime.parse(json['ts_client'] as String),
    payload: Map<String, dynamic>.from(json['payload'] as Map),
  );
}

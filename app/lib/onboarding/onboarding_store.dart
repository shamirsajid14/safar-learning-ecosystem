import 'dart:convert';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import 'onboarding_answers.dart';

/// A saved, unfinished onboarding: the answers so far and the question on screen.
class OnboardingDraft {
  const OnboardingDraft({
    required this.userId,
    required this.forSibling,
    required this.stepName,
    required this.answers,
  });

  /// The signed-in user the draft belongs to; another user never sees it.
  final String userId;
  final bool forSibling;
  final String stepName;
  final OnboardingAnswers answers;
}

/// The guardian's own answers from an earlier onboarding on this device, so adding
/// a sibling can skip the guardian question.
class KnownGuardian {
  const KnownGuardian({
    required this.userId,
    required this.name,
    required this.relationship,
  });

  final String userId;
  final String name;
  final String relationship;
}

/// Device storage for onboarding. Answers include a child's name and date of birth,
/// so the real one is the platform's encrypted secure storage, and everything is
/// cleared on sign-out. Tests use [MemoryOnboardingStore].
abstract class OnboardingStore {
  static const receiptKey = 'safar.deletion.receipt';
  Future<Iterable<String>> keys();

  Future<void> clearPlay(Set<String> ids) async {
    if (ids.isEmpty) return;
    for (final key in (await keys()).toList()) {
      if (ids.any(
        (id) =>
            key.startsWith('safar.play.$id.') ||
            key.startsWith('safar.play.debug.$id.'),
      )) {
        await delete(key);
      }
    }
  }

  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> delete(String key);

  static const _draftKey = 'safar.onboarding_draft';
  static const _guardianKey = 'safar.known_guardian';

  Future<OnboardingDraft?> readDraft(String userId) async {
    final raw = await read(_draftKey);
    if (raw == null) return null;
    try {
      final json = jsonDecode(raw) as Map<String, dynamic>;
      if (json['user_id'] != userId) return null;
      return OnboardingDraft(
        userId: userId,
        forSibling: json['for_sibling'] as bool? ?? false,
        stepName: json['step'] as String? ?? '',
        answers: OnboardingAnswers.fromJson(
          json['answers'] as Map<String, dynamic>,
        ),
      );
    } on Object {
      return null; // an unreadable draft just starts over
    }
  }

  Future<void> writeDraft(OnboardingDraft draft) => write(
    _draftKey,
    jsonEncode({
      'user_id': draft.userId,
      'for_sibling': draft.forSibling,
      'step': draft.stepName,
      'answers': draft.answers.toJson(),
    }),
  );

  Future<void> clearDraft() => delete(_draftKey);

  Future<KnownGuardian?> readGuardian(String userId) async {
    final raw = await read(_guardianKey);
    if (raw == null) return null;
    try {
      final json = jsonDecode(raw) as Map<String, dynamic>;
      if (json['user_id'] != userId) return null;
      return KnownGuardian(
        userId: userId,
        name: json['name'] as String,
        relationship: json['relationship'] as String,
      );
    } on Object {
      return null;
    }
  }

  Future<void> writeGuardian(KnownGuardian g) => write(
    _guardianKey,
    jsonEncode({
      'user_id': g.userId,
      'name': g.name,
      'relationship': g.relationship,
    }),
  );

  /// On sign-out.
  Future<void> clearAll() async {
    await delete(_draftKey);
    await delete(_guardianKey);
  }
}

class SecureOnboardingStore extends OnboardingStore {
  @override
  Future<Iterable<String>> keys() async => (await _storage.readAll()).keys;
  SecureOnboardingStore([FlutterSecureStorage? storage])
    : _storage = storage ?? const FlutterSecureStorage();

  final FlutterSecureStorage _storage;

  @override
  Future<String?> read(String key) => _storage.read(key: key);

  @override
  Future<void> write(String key, String value) =>
      _storage.write(key: key, value: value);

  @override
  Future<void> delete(String key) => _storage.delete(key: key);
}

class MemoryOnboardingStore extends OnboardingStore {
  @override
  Future<Iterable<String>> keys() async => values.keys;
  final values = <String, String>{};

  @override
  Future<String?> read(String key) async => values[key];

  @override
  Future<void> write(String key, String value) async => values[key] = value;

  @override
  Future<void> delete(String key) async => values.remove(key);
}

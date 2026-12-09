import 'models.dart';

class CareTeamMember {
  const CareTeamMember({
    required this.id,
    required this.role,
    required this.active,
    required this.revoked,
    this.name,
  });

  final String id;
  final String role;
  final String? name;
  final bool active;
  final bool revoked;

  factory CareTeamMember.fromJson(Map<String, dynamic> json) => CareTeamMember(
    id: json['id'] as String,
    role: json['role'] as String,
    name: json['staff_name'] as String?,
    active: json['access_active'] == true,
    revoked: json['revoked_at'] != null,
  );
}

class RecentActivity {
  const RecentActivity(this.activity, this.completedAt);

  final String activity;
  final DateTime completedAt;

  factory RecentActivity.fromJson(Map<String, dynamic> json) => RecentActivity(
    json['activity'] as String,
    DateTime.parse(json['completed_at'] as String),
  );
}

class PracticeScore {
  const PracticeScore(this.dimension, this.score);

  final String dimension;
  final double score;

  factory PracticeScore.fromJson(Map<String, dynamic> json) => PracticeScore(
    json['dimension'] as String,
    (json['score'] as num).toDouble(),
  );
}

class PlanVersion {
  const PlanVersion({
    required this.version,
    required this.active,
    required this.date,
    required this.modules,
    this.reason,
  });

  final int version;
  final bool active;
  final DateTime date;
  final String? reason;
  final List<PlanModuleWeight> modules;

  factory PlanVersion.fromJson(Map<String, dynamic> json) => PlanVersion(
    version: json['version'] as int,
    active: json['status'] == 'active',
    date: DateTime.parse(json['created_at'] as String),
    modules: [
      for (final entry in json['modules'] as List)
        PlanModuleWeight.fromJson(entry as Map<String, dynamic>),
    ],
    reason: json['reason'] as String?,
  );
}

class PracticeReview {
  const PracticeReview({
    required this.baseline,
    required this.recheck,
    required this.history,
    this.recheckAt,
  });

  final List<PracticeScore> baseline;
  final List<PracticeScore> recheck;
  final List<PlanVersion> history;
  final DateTime? recheckAt;

  factory PracticeReview.fromJson(Map<String, dynamic> json) => PracticeReview(
    baseline: [
      for (final entry in json['baseline'] as List)
        PracticeScore.fromJson(entry as Map<String, dynamic>),
    ],
    recheck: [
      for (final entry in json['latest_recheck'] as List)
        PracticeScore.fromJson(entry as Map<String, dynamic>),
    ],
    recheckAt: DateTime.tryParse(json['latest_recheck_at'] as String? ?? ''),
    history: [
      for (final entry in json['plan_history'] as List)
        PlanVersion.fromJson(entry as Map<String, dynamic>),
    ],
  );
}

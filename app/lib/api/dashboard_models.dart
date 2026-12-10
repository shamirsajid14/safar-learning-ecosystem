import 'models.dart';

class CareTeamMember {
  const CareTeamMember({
    required this.id,
    required this.role,
    required this.active,
    required this.revoked,
    this.userId,
    this.name,
  });

  final String id;
  final String? userId;
  final String role;
  final String? name;
  final bool active;
  final bool revoked;

  factory CareTeamMember.fromJson(Map<String, dynamic> json) => CareTeamMember(
    id: json['id'] as String,
    userId: json['user_id'] as String?,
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

class TeacherClassSummary {
  const TeacherClassSummary({
    required this.id,
    required this.name,
    required this.createdAt,
    required this.eligibleCount,
    required this.unavailableCount,
  });

  final String id;
  final String name;
  final DateTime createdAt;
  final int eligibleCount;
  final int unavailableCount;

  factory TeacherClassSummary.fromJson(Map<String, dynamic> json) =>
      TeacherClassSummary(
        id: json['id'] as String,
        name: json['name'] as String,
        createdAt: DateTime.parse(json['created_at'] as String),
        eligibleCount: (json['eligible_count'] as num?)?.toInt() ?? 0,
        unavailableCount: (json['unavailable_count'] as num?)?.toInt() ?? 0,
      );
}

class TeacherClassMember {
  const TeacherClassMember({
    required this.id,
    required this.accessAvailable,
    this.unavailableReason,
    this.childId,
    this.childName,
    this.ageBand,
    this.avatar,
    this.assignments = const [],
  });

  final String id;
  final bool accessAvailable;
  final String? unavailableReason;
  final String? childId;
  final String? childName;
  final String? ageBand;
  final String? avatar;
  final List<PracticeAssignment> assignments;

  factory TeacherClassMember.fromJson(Map<String, dynamic> json) =>
      TeacherClassMember(
        id: json['id'] as String,
        accessAvailable: json['access_available'] == true,
        unavailableReason: json['unavailable_reason'] as String?,
        childId: json['child_id'] as String?,
        childName: json['child_name'] as String?,
        ageBand: json['age_band'] as String?,
        avatar: json['avatar'] as String?,
        assignments: [
          for (final entry in (json['assignments'] as List? ?? const []))
            PracticeAssignment.fromJson(entry as Map<String, dynamic>),
        ],
      );
}

class TeacherClassDetail {
  const TeacherClassDetail({
    required this.id,
    required this.name,
    required this.createdAt,
    required this.members,
  });

  final String id;
  final String name;
  final DateTime createdAt;
  final List<TeacherClassMember> members;

  factory TeacherClassDetail.fromJson(Map<String, dynamic> json) =>
      TeacherClassDetail(
        id: json['id'] as String,
        name: json['name'] as String,
        createdAt: DateTime.parse(json['created_at'] as String),
        members: [
          for (final entry in (json['members'] as List? ?? const []))
            TeacherClassMember.fromJson(entry as Map<String, dynamic>),
        ],
      );
}

class ClassAssignmentItem {
  const ClassAssignmentItem({required this.childId, required this.assignment});

  final String childId;
  final PracticeAssignment assignment;

  factory ClassAssignmentItem.fromJson(Map<String, dynamic> json) =>
      ClassAssignmentItem(
        childId: json['child_id'] as String,
        assignment: PracticeAssignment.fromJson(
          json['assignment'] as Map<String, dynamic>,
        ),
      );
}

class ClassAssignmentBatchResult {
  const ClassAssignmentBatchResult({
    required this.classId,
    required this.activity,
    required this.createdCount,
    required this.replayed,
    required this.assignments,
  });

  final String classId;
  final String activity;
  final int createdCount;
  final bool replayed;
  final List<ClassAssignmentItem> assignments;

  factory ClassAssignmentBatchResult.fromJson(Map<String, dynamic> json) =>
      ClassAssignmentBatchResult(
        classId: json['class_id'] as String,
        activity: json['activity'] as String,
        createdCount: (json['created_count'] as num).toInt(),
        replayed: json['replayed'] == true,
        assignments: [
          for (final entry in (json['assignments'] as List? ?? const []))
            ClassAssignmentItem.fromJson(entry as Map<String, dynamic>),
        ],
      );
}

class LearningHistoryItem {
  const LearningHistoryItem({
    required this.id,
    required this.activity,
    required this.category,
    required this.status,
    required this.occurredAt,
    this.dayIndex,
    this.dueDate,
    this.recheckSequence,
  });

  final String id;
  final String activity;
  final String category;
  final String status;
  final DateTime occurredAt;
  final int? dayIndex;
  final DateTime? dueDate;
  final int? recheckSequence;

  factory LearningHistoryItem.fromJson(Map<String, dynamic> json) =>
      LearningHistoryItem(
        id: json['id'] as String,
        activity: json['activity'] as String,
        category: json['category'] as String,
        status: json['status'] as String,
        occurredAt: DateTime.parse(json['occurred_at'] as String),
        dayIndex: json['day_index'] as int?,
        dueDate: DateTime.tryParse(json['due_date'] as String? ?? ''),
        recheckSequence: json['recheck_sequence'] as int?,
      );
}

class NextPracticeSummary {
  const NextPracticeSummary({
    required this.phase,
    required this.suggestedActivities,
    required this.pendingAssignments,
    required this.planModules,
    this.dayIndex,
    this.recheckSequence,
  });

  final String phase;
  final int? dayIndex;
  final int? recheckSequence;
  final List<String> suggestedActivities;
  final List<String> pendingAssignments;
  final List<String> planModules;

  factory NextPracticeSummary.fromJson(Map<String, dynamic> json) =>
      NextPracticeSummary(
        phase: json['phase'] as String,
        dayIndex: json['day_index'] as int?,
        recheckSequence: json['recheck_sequence'] as int?,
        suggestedActivities: List<String>.from(
          (json['suggested_activities'] as List?) ?? const [],
        ),
        pendingAssignments: List<String>.from(
          (json['pending_assignments'] as List?) ?? const [],
        ),
        planModules: List<String>.from(
          (json['plan_modules'] as List?) ?? const [],
        ),
      );
}

class BaselineSummary {
  const BaselineSummary({
    required this.hasBaseline,
    required this.dimensionsTracked,
    this.latestRecheckAt,
    this.steadyOrGrowingCount,
  });

  final bool hasBaseline;
  final DateTime? latestRecheckAt;
  final int dimensionsTracked;
  final int? steadyOrGrowingCount;

  factory BaselineSummary.fromJson(Map<String, dynamic> json) =>
      BaselineSummary(
        hasBaseline: json['has_baseline'] == true,
        latestRecheckAt: DateTime.tryParse(
          json['latest_recheck_at'] as String? ?? '',
        ),
        dimensionsTracked: (json['dimensions_tracked'] as num?)?.toInt() ?? 0,
        steadyOrGrowingCount: (json['steady_or_growing_count'] as num?)
            ?.toInt(),
      );
}

class LearningHistory {
  const LearningHistory({
    required this.childId,
    required this.hasMore,
    required this.week1CompletedDays,
    required this.week1TotalDays,
    required this.nextPractice,
    required this.baselineSummary,
    required this.items,
    this.appliedDays,
  });

  final String childId;
  final int? appliedDays;
  final bool hasMore;
  final List<int> week1CompletedDays;
  final int week1TotalDays;
  final NextPracticeSummary nextPractice;
  final BaselineSummary baselineSummary;
  final List<LearningHistoryItem> items;

  factory LearningHistory.fromJson(Map<String, dynamic> json) =>
      LearningHistory(
        childId: json['child_id'] as String,
        appliedDays: json['applied_days'] as int?,
        hasMore: json['has_more'] == true,
        week1CompletedDays: [
          for (final day in (json['week1_completed_days'] as List? ?? const []))
            (day as num).toInt(),
        ],
        week1TotalDays: (json['week1_total_days'] as num?)?.toInt() ?? 7,
        nextPractice: NextPracticeSummary.fromJson(
          json['next_practice'] as Map<String, dynamic>,
        ),
        baselineSummary: BaselineSummary.fromJson(
          json['baseline_summary'] as Map<String, dynamic>,
        ),
        items: [
          for (final entry in (json['items'] as List? ?? const []))
            LearningHistoryItem.fromJson(entry as Map<String, dynamic>),
        ],
      );
}

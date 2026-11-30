/// The onboarding answers (PROJECT.md §6 "Onboarding"), as a mutable draft that can be
/// saved on the device and turned into the `POST /onboarding` body.
///
/// Nothing here is an assessment (rule #10): these are context answers only.
class OnboardingAnswers {
  bool consentTerms = false;
  bool consentAudio = false;
  bool consentVideo = false;
  bool consentTeacherShare = false;

  String guardianName = '';
  String? guardianRelationship;

  String childName = '';

  /// Date only (no time zone meaning).
  DateTime? dateOfBirth;
  String? area;

  /// `school` or `home_school`.
  String? schooling;

  /// An existing school picked from the search, or null with [newSchoolName] set.
  String? schoolId;

  /// The picked school's name (for display), or the name typed for a new school.
  String schoolName = '';
  bool schoolIsNew = false;
  String? grade;

  List<String> homeLanguages = [];
  String? gender;
  String? avatar;

  bool get attendsSchool => schooling == 'school';

  Map<String, dynamic> toJson() => {
    'consent_terms': consentTerms,
    'consent_audio': consentAudio,
    'consent_video': consentVideo,
    'consent_teacher_share': consentTeacherShare,
    'guardian_name': guardianName,
    'guardian_relationship': guardianRelationship,
    'child_name': childName,
    'date_of_birth': dateOfBirth == null ? null : isoDate(dateOfBirth!),
    'area': area,
    'schooling': schooling,
    'school_id': schoolId,
    'school_name': schoolName,
    'school_is_new': schoolIsNew,
    'grade': grade,
    'home_languages': homeLanguages,
    'gender': gender,
    'avatar': avatar,
  };

  static OnboardingAnswers fromJson(Map<String, dynamic> json) {
    final dob = json['date_of_birth'] as String?;
    return OnboardingAnswers()
      ..consentTerms = json['consent_terms'] as bool? ?? false
      ..consentAudio = json['consent_audio'] as bool? ?? false
      ..consentVideo = json['consent_video'] as bool? ?? false
      ..consentTeacherShare = json['consent_teacher_share'] as bool? ?? false
      ..guardianName = json['guardian_name'] as String? ?? ''
      ..guardianRelationship = json['guardian_relationship'] as String?
      ..childName = json['child_name'] as String? ?? ''
      ..dateOfBirth = dob == null ? null : DateTime.tryParse(dob)
      ..area = json['area'] as String?
      ..schooling = json['schooling'] as String?
      ..schoolId = json['school_id'] as String?
      ..schoolName = json['school_name'] as String? ?? ''
      ..schoolIsNew = json['school_is_new'] as bool? ?? false
      ..grade = json['grade'] as String?
      ..homeLanguages = [
        for (final l in (json['home_languages'] as List?) ?? const [])
          l as String,
      ]
      ..gender = json['gender'] as String?
      ..avatar = json['avatar'] as String?;
  }

  /// The `POST /onboarding` body. [guardianPhone] is the signed-in phone, never
  /// asked again. School fields are sent only for a child who goes to school.
  Map<String, dynamic> toRequest({
    required String guardianPhone,
    required String locale,
  }) => {
    'guardian_name': guardianName.trim(),
    'guardian_relationship': guardianRelationship,
    'guardian_phone': guardianPhone,
    'locale': locale,
    'child_name': childName.trim(),
    'date_of_birth': dateOfBirth == null ? null : isoDate(dateOfBirth!),
    'area': area,
    'schooling': schooling,
    if (attendsSchool && !schoolIsNew) 'school_id': schoolId,
    if (attendsSchool && schoolIsNew) 'school_name': schoolName.trim(),
    if (attendsSchool) 'grade': grade,
    'home_languages': homeLanguages,
    'gender': gender,
    'avatar': avatar,
    'consent': {
      'terms': consentTerms,
      'audio': consentAudio,
      'video': consentVideo,
      'teacher_share': consentTeacherShare,
    },
  };
}

String isoDate(DateTime d) =>
    '${d.year.toString().padLeft(4, '0')}-'
    '${d.month.toString().padLeft(2, '0')}-'
    '${d.day.toString().padLeft(2, '0')}';

/// Whole years between [dob] and [today], like the backend's `age_in_years`.
int ageInYears(DateTime dob, DateTime today) {
  var years = today.year - dob.year;
  if (today.month < dob.month ||
      (today.month == dob.month && today.day < dob.day)) {
    years--;
  }
  return years;
}

/// D2: the product supports ages 5 to 12.
const minSupportedAge = 5;
const maxSupportedAge = 12;

bool isSupportedAge(DateTime dob, DateTime today) {
  final age = ageInYears(dob, today);
  return age >= minSupportedAge && age <= maxSupportedAge;
}

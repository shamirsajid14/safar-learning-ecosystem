// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'Safar';

  @override
  String get languageLabel => 'Language';

  @override
  String get languageEnglish => 'English';

  @override
  String get languageUrdu => 'اردو';

  @override
  String get languageRomanUrdu => 'Roman Urdu';

  @override
  String get loginTitle => 'Sign in';

  @override
  String get loginPhonePrompt => 'Your phone number';

  @override
  String get loginPhoneInvalid =>
      'Please enter a Pakistani mobile number, like 0300 1234567.';

  @override
  String get loginSendCode => 'Send me a code';

  @override
  String loginCodePrompt(String phone) {
    return 'Enter the 6-digit code we sent to $phone';
  }

  @override
  String get loginCodeInvalid => 'The code has 6 digits.';

  @override
  String get loginVerify => 'Sign in';

  @override
  String get loginChangeNumber => 'Use a different number';

  @override
  String get loginWrongCode =>
      'That code didn\'t work. Please check it and try again.';

  @override
  String get loginTooManyRequests =>
      'Too many codes were asked for. Please wait a few minutes and try again.';

  @override
  String loginDevCode(String code) {
    return 'Development code: $code';
  }

  @override
  String get errorNoConnection =>
      'Can\'t reach Safar right now. Please check the internet and try again.';

  @override
  String get errorGeneric => 'Something went wrong. Please try again.';

  @override
  String get homeSignedIn => 'You are signed in.';

  @override
  String get signOut => 'Sign out';

  @override
  String get debugQueueTitle => 'Event queue (debug)';

  @override
  String debugQueuePending(int count) {
    return 'Waiting to send: $count';
  }

  @override
  String debugQueueParked(int count) {
    return 'Held back (server refused): $count';
  }

  @override
  String debugLastSync(String result) {
    return 'Last sync: $result';
  }

  @override
  String get debugNever => 'never';

  @override
  String get debugSyncNow => 'Sync now';

  @override
  String get debugChildId => 'Child ID';

  @override
  String get debugAddTestEvents => 'Add 3 test events';

  @override
  String get debugOpenQueue => 'Event queue';

  @override
  String onbProgress(int current, int total) {
    return 'Question $current of $total';
  }

  @override
  String get onbBack => 'Back';

  @override
  String get onbNext => 'Next';

  @override
  String get onbSkip => 'Skip';

  @override
  String get onbSubmit => 'Finish';

  @override
  String get onbAddChildTitle => 'Add a child';

  @override
  String get onbOptionsFailed =>
      'Can\'t load the choices right now. Please check the internet.';

  @override
  String get tryAgain => 'Try again';

  @override
  String get onbChoiceRequired => 'Please choose one.';

  @override
  String get onbConsentTitle => 'Before we start';

  @override
  String get onbConsentIntro =>
      'Safar uses your answers only to choose activities for your child. You can change these choices later in settings.';

  @override
  String get onbConsentTerms =>
      'I agree to Safar\'s terms of use and privacy notice';

  @override
  String get onbConsentTermsHelp =>
      'Required. Your child\'s information is kept private and is never shared without your permission.';

  @override
  String get onbConsentAudio => 'Voice recordings';

  @override
  String get onbConsentAudioHelp =>
      'Some activities ask your child to speak. Can Safar keep these recordings? If you say no, your child can still play everything else.';

  @override
  String get onbConsentVideo => 'Video';

  @override
  String get onbConsentVideoHelp =>
      'Can Safar keep short videos from activities that use the camera? You can say no.';

  @override
  String get onbConsentTeacher => 'Share with a teacher';

  @override
  String get onbConsentTeacherHelp =>
      'Let a teacher you invite see how your child is doing. You choose the teacher later.';

  @override
  String get onbConsentTermsRequired =>
      'To continue, please agree to the terms.';

  @override
  String get onbGuardianTitle => 'About you';

  @override
  String get onbGuardianName => 'Your name';

  @override
  String get onbGuardianRelationship => 'You are the child\'s';

  @override
  String get onbGuardianNameRequired => 'Please write your name.';

  @override
  String get relMother => 'Mother';

  @override
  String get relFather => 'Father';

  @override
  String get relGuardian => 'Guardian';

  @override
  String get relTeacher => 'Teacher';

  @override
  String get onbChildNameTitle => 'What is your child\'s name or nickname?';

  @override
  String get onbChildNameRequired => 'Please write a name or nickname.';

  @override
  String get onbDobTitle => 'When was your child born?';

  @override
  String get onbDobHelp => 'Safar is made for children aged 5 to 12.';

  @override
  String get onbDobPick => 'Choose the date';

  @override
  String get onbDobChange => 'Change the date';

  @override
  String get onbDobRequired => 'Please choose the date of birth.';

  @override
  String get onbDobOutOfRange =>
      'Safar is made for children aged 5 to 12, so this date can\'t be used. Please check it.';

  @override
  String get onbAreaTitle => 'Where do you live?';

  @override
  String get areaKarachi => 'Karachi';

  @override
  String get areaLahore => 'Lahore';

  @override
  String get areaIslamabad => 'Islamabad';

  @override
  String get areaRawalpindi => 'Rawalpindi';

  @override
  String get areaFaisalabad => 'Faisalabad';

  @override
  String get areaMultan => 'Multan';

  @override
  String get areaPeshawar => 'Peshawar';

  @override
  String get areaQuetta => 'Quetta';

  @override
  String get areaOther => 'Somewhere else';

  @override
  String get onbSchoolingTitle => 'Does your child go to school?';

  @override
  String get schoolingSchool => 'Yes, to a school';

  @override
  String get schoolingHome => 'No, learns at home';

  @override
  String get onbSchoolTitle => 'Which school?';

  @override
  String get onbSchoolSearch => 'Search by school name';

  @override
  String get onbSchoolNoResults => 'No school found with that name.';

  @override
  String get onbSchoolNotListed => 'My child\'s school isn\'t in the list';

  @override
  String get onbSchoolBackToSearch => 'Search the list instead';

  @override
  String get onbSchoolNewName => 'School name';

  @override
  String get onbSchoolRequired => 'Please pick the school, or write its name.';

  @override
  String get onbGradeTitle => 'Which class is your child in?';

  @override
  String get gradePlaygroup => 'Playgroup';

  @override
  String get gradeNursery => 'Nursery';

  @override
  String get gradePrep => 'Prep';

  @override
  String gradeClass(String number) {
    return 'Class $number';
  }

  @override
  String get onbLanguagesTitle => 'Which languages do you speak at home?';

  @override
  String get onbLanguagesHelp => 'Choose all that apply.';

  @override
  String get onbLanguagesRequired => 'Please choose at least one.';

  @override
  String get langUrdu => 'Urdu';

  @override
  String get langEnglish => 'English';

  @override
  String get langPunjabi => 'Punjabi';

  @override
  String get langPashto => 'Pashto';

  @override
  String get langSindhi => 'Sindhi';

  @override
  String get langOther => 'Another language';

  @override
  String get onbGenderTitle => 'Your child is a';

  @override
  String get onbOptionalHelp => 'You can skip this question.';

  @override
  String get genderMale => 'Boy';

  @override
  String get genderFemale => 'Girl';

  @override
  String get genderOther => 'Other';

  @override
  String get genderPreferNot => 'Prefer not to say';

  @override
  String get onbAvatarTitle => 'Pick a picture for your child';

  @override
  String get onbAvatarHelp => 'Your child can choose or change it later.';

  @override
  String get avatarFox => 'Fox';

  @override
  String get avatarOwl => 'Owl';

  @override
  String get avatarPanda => 'Panda';

  @override
  String get avatarRobot => 'Robot';

  @override
  String get avatarStar => 'Star';

  @override
  String get onbReviewTitle => 'Check your answers';

  @override
  String get onbReviewEdit => 'Change';

  @override
  String get onbReviewPhone => 'Your phone';

  @override
  String get onbReviewConsent => 'Permissions';

  @override
  String get onbReviewGuardian => 'You';

  @override
  String get onbReviewChild => 'Child';

  @override
  String get onbReviewDob => 'Date of birth';

  @override
  String get onbReviewArea => 'Area';

  @override
  String get onbReviewSchooling => 'School';

  @override
  String get onbReviewGrade => 'Class';

  @override
  String get onbReviewLanguages => 'Home languages';

  @override
  String get onbReviewGender => 'Gender';

  @override
  String get onbReviewAvatar => 'Picture';

  @override
  String get onbNotGiven => 'Not given';

  @override
  String get onbYes => 'Yes';

  @override
  String get onbNo => 'No';

  @override
  String onbConsentSummary(
    String terms,
    String audio,
    String video,
    String teacher,
  ) {
    return 'Terms: $terms. Voice: $audio. Video: $video. Teacher: $teacher.';
  }

  @override
  String get onbSubmitNeedsLook => 'Some answers need another look.';

  @override
  String get pickerTitle => 'Who is playing?';

  @override
  String get pickerAddChild => 'Add a child';

  @override
  String ageBand(String from, String to) {
    return 'Age $from to $to';
  }

  @override
  String homePlaying(String name) {
    return '$name is playing';
  }

  @override
  String get homeChangeChild => 'Change child';
}

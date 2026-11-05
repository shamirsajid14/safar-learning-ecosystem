import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_ur.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'gen/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('ur'),
    Locale.fromSubtags(languageCode: 'ur', scriptCode: 'Latn'),
  ];

  /// App name shown in the title bar.
  ///
  /// In en, this message translates to:
  /// **'Safar'**
  String get appTitle;

  /// Label on the language switch button.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get languageLabel;

  /// Endonym: always written in English, in every locale.
  ///
  /// In en, this message translates to:
  /// **'English'**
  String get languageEnglish;

  /// Endonym: always written in Urdu script, in every locale.
  ///
  /// In en, this message translates to:
  /// **'اردو'**
  String get languageUrdu;

  /// Endonym: always written in Latin script, in every locale.
  ///
  /// In en, this message translates to:
  /// **'Roman Urdu'**
  String get languageRomanUrdu;

  /// Title of the phone-number and code screens.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get loginTitle;

  /// Label above the phone number field.
  ///
  /// In en, this message translates to:
  /// **'Your phone number'**
  String get loginPhonePrompt;

  /// Shown when the phone number is not a Pakistani mobile number.
  ///
  /// In en, this message translates to:
  /// **'Please enter a Pakistani mobile number, like 0300 1234567.'**
  String get loginPhoneInvalid;

  /// Button that asks the server to send a login code by SMS.
  ///
  /// In en, this message translates to:
  /// **'Send me a code'**
  String get loginSendCode;

  /// Label above the code field.
  ///
  /// In en, this message translates to:
  /// **'Enter the 6-digit code we sent to {phone}'**
  String loginCodePrompt(String phone);

  /// Shown when the code is not 6 digits.
  ///
  /// In en, this message translates to:
  /// **'The code has 6 digits.'**
  String get loginCodeInvalid;

  /// Button that checks the code.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get loginVerify;

  /// Goes back to the phone number screen.
  ///
  /// In en, this message translates to:
  /// **'Use a different number'**
  String get loginChangeNumber;

  /// The server refused the code (wrong, expired or too many tries).
  ///
  /// In en, this message translates to:
  /// **'That code didn\'t work. Please check it and try again.'**
  String get loginWrongCode;

  /// The server rate-limited code requests.
  ///
  /// In en, this message translates to:
  /// **'Too many codes were asked for. Please wait a few minutes and try again.'**
  String get loginTooManyRequests;

  /// Debug builds only: the code the development server returned.
  ///
  /// In en, this message translates to:
  /// **'Development code: {code}'**
  String loginDevCode(String code);

  /// Network error.
  ///
  /// In en, this message translates to:
  /// **'Can\'t reach Safar right now. Please check the internet and try again.'**
  String get errorNoConnection;

  /// Any other error.
  ///
  /// In en, this message translates to:
  /// **'Something went wrong. Please try again.'**
  String get errorGeneric;

  /// Placeholder home screen after sign-in (foundations slice).
  ///
  /// In en, this message translates to:
  /// **'You are signed in.'**
  String get homeSignedIn;

  /// Sign-out button.
  ///
  /// In en, this message translates to:
  /// **'Sign out'**
  String get signOut;

  /// Debug builds only: title of the event queue screen.
  ///
  /// In en, this message translates to:
  /// **'Event queue (debug)'**
  String get debugQueueTitle;

  /// Debug only: number of events not yet sent.
  ///
  /// In en, this message translates to:
  /// **'Waiting to send: {count}'**
  String debugQueuePending(int count);

  /// Debug only: events the server refused, kept on the device.
  ///
  /// In en, this message translates to:
  /// **'Held back (server refused): {count}'**
  String debugQueueParked(int count);

  /// Debug only: the last sync result.
  ///
  /// In en, this message translates to:
  /// **'Last sync: {result}'**
  String debugLastSync(String result);

  /// Debug only: no sync has happened yet.
  ///
  /// In en, this message translates to:
  /// **'never'**
  String get debugNever;

  /// Debug only: sync the queue now.
  ///
  /// In en, this message translates to:
  /// **'Sync now'**
  String get debugSyncNow;

  /// Debug only: field for the child the test events belong to.
  ///
  /// In en, this message translates to:
  /// **'Child ID'**
  String get debugChildId;

  /// Debug only: queue three test events.
  ///
  /// In en, this message translates to:
  /// **'Add 3 test events'**
  String get debugAddTestEvents;

  /// Debug only: opens the event queue screen.
  ///
  /// In en, this message translates to:
  /// **'Event queue'**
  String get debugOpenQueue;

  /// Onboarding progress line. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Question {current} of {total}'**
  String onbProgress(int current, int total);

  /// Goes to the previous question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Back'**
  String get onbBack;

  /// Goes to the next question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Next'**
  String get onbNext;

  /// Skips an optional question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Skip'**
  String get onbSkip;

  /// Sends the onboarding answers. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Finish'**
  String get onbSubmit;

  /// Title of the flow for a sibling. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Add a child'**
  String get onbAddChildTitle;

  /// Options could not be loaded. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Can\'t load the choices right now. Please check the internet.'**
  String get onbOptionsFailed;

  /// Retry button. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get tryAgain;

  /// A single-choice question has no answer yet. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Please choose one.'**
  String get onbChoiceRequired;

  /// Consent screen title. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Before we start'**
  String get onbConsentTitle;

  /// Consent intro. CONTENT: needs legal and native-speaker review. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Safar uses your answers only to choose activities for your child. You can change these choices later in settings.'**
  String get onbConsentIntro;

  /// Required consent. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'I agree to Safar\'s terms of use and privacy notice'**
  String get onbConsentTerms;

  /// Explains the terms toggle. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Required. Your child\'s information is kept private and is never shared without your permission.'**
  String get onbConsentTermsHelp;

  /// Audio consent. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Voice recordings'**
  String get onbConsentAudio;

  /// Explains audio consent. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Some activities ask your child to speak. Can Safar keep these recordings? If you say no, your child can still play everything else.'**
  String get onbConsentAudioHelp;

  /// Video consent. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Video'**
  String get onbConsentVideo;

  /// Explains video consent. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Can Safar keep short videos from activities that use the camera? You can say no.'**
  String get onbConsentVideoHelp;

  /// Teacher-sharing consent. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Share with a teacher'**
  String get onbConsentTeacher;

  /// Explains teacher-sharing consent. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Let a teacher you invite see how your child is doing. You choose the teacher later.'**
  String get onbConsentTeacherHelp;

  /// Terms not accepted yet. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'To continue, please agree to the terms.'**
  String get onbConsentTermsRequired;

  /// Guardian screen title. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'About you'**
  String get onbGuardianTitle;

  /// Guardian name field. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Your name'**
  String get onbGuardianName;

  /// Relationship question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'You are the child\'s'**
  String get onbGuardianRelationship;

  /// Guardian name missing. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Please write your name.'**
  String get onbGuardianNameRequired;

  /// Relationship option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Mother'**
  String get relMother;

  /// Relationship option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Father'**
  String get relFather;

  /// Relationship option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Guardian'**
  String get relGuardian;

  /// Relationship option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Teacher'**
  String get relTeacher;

  /// Child name question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'What is your child\'s name or nickname?'**
  String get onbChildNameTitle;

  /// Child name missing. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Please write a name or nickname.'**
  String get onbChildNameRequired;

  /// DOB question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'When was your child born?'**
  String get onbDobTitle;

  /// Age range note. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Safar is made for children aged 5 to 12.'**
  String get onbDobHelp;

  /// Opens the date picker. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Choose the date'**
  String get onbDobPick;

  /// Re-opens the date picker. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Change the date'**
  String get onbDobChange;

  /// DOB missing. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Please choose the date of birth.'**
  String get onbDobRequired;

  /// Age outside 5-12. Kind, addressed to the guardian, never the child. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Safar is made for children aged 5 to 12, so this date can\'t be used. Please check it.'**
  String get onbDobOutOfRange;

  /// Area question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Where do you live?'**
  String get onbAreaTitle;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Karachi'**
  String get areaKarachi;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Lahore'**
  String get areaLahore;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Islamabad'**
  String get areaIslamabad;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Rawalpindi'**
  String get areaRawalpindi;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Faisalabad'**
  String get areaFaisalabad;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Multan'**
  String get areaMultan;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Peshawar'**
  String get areaPeshawar;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Quetta'**
  String get areaQuetta;

  /// Area option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Somewhere else'**
  String get areaOther;

  /// Schooling question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Does your child go to school?'**
  String get onbSchoolingTitle;

  /// Schooling option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Yes, to a school'**
  String get schoolingSchool;

  /// Schooling option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'No, learns at home'**
  String get schoolingHome;

  /// School question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Which school?'**
  String get onbSchoolTitle;

  /// School search field. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Search by school name'**
  String get onbSchoolSearch;

  /// School search empty. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'No school found with that name.'**
  String get onbSchoolNoResults;

  /// Switches to typing a new school name. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'My child\'s school isn\'t in the list'**
  String get onbSchoolNotListed;

  /// Switches back to the school search. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Search the list instead'**
  String get onbSchoolBackToSearch;

  /// New school name field. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'School name'**
  String get onbSchoolNewName;

  /// School missing. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Please pick the school, or write its name.'**
  String get onbSchoolRequired;

  /// Grade question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Which class is your child in?'**
  String get onbGradeTitle;

  /// Grade option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Playgroup'**
  String get gradePlaygroup;

  /// Grade option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Nursery'**
  String get gradeNursery;

  /// Grade option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Prep'**
  String get gradePrep;

  /// Numbered grade option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Class {number}'**
  String gradeClass(String number);

  /// Home languages question. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Which languages do you speak at home?'**
  String get onbLanguagesTitle;

  /// Multi-select hint. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Choose all that apply.'**
  String get onbLanguagesHelp;

  /// No language chosen. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Please choose at least one.'**
  String get onbLanguagesRequired;

  /// Language option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Urdu'**
  String get langUrdu;

  /// Language option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'English'**
  String get langEnglish;

  /// Language option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Punjabi'**
  String get langPunjabi;

  /// Language option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Pashto'**
  String get langPashto;

  /// Language option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Sindhi'**
  String get langSindhi;

  /// Language option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Another language'**
  String get langOther;

  /// Gender question (optional). First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Your child is a'**
  String get onbGenderTitle;

  /// Optional-question hint. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'You can skip this question.'**
  String get onbOptionalHelp;

  /// Gender option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Boy'**
  String get genderMale;

  /// Gender option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Girl'**
  String get genderFemale;

  /// Gender option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Other'**
  String get genderOther;

  /// Gender option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Prefer not to say'**
  String get genderPreferNot;

  /// Avatar question (optional). First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Pick a picture for your child'**
  String get onbAvatarTitle;

  /// Avatar hint. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Your child can choose or change it later.'**
  String get onbAvatarHelp;

  /// Avatar option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Fox'**
  String get avatarFox;

  /// Avatar option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Owl'**
  String get avatarOwl;

  /// Avatar option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Panda'**
  String get avatarPanda;

  /// Avatar option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Robot'**
  String get avatarRobot;

  /// Avatar option. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Star'**
  String get avatarStar;

  /// Review title. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Check your answers'**
  String get onbReviewTitle;

  /// Edit an answer from the review screen. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Change'**
  String get onbReviewEdit;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Your phone'**
  String get onbReviewPhone;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Permissions'**
  String get onbReviewConsent;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'You'**
  String get onbReviewGuardian;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Child'**
  String get onbReviewChild;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Date of birth'**
  String get onbReviewDob;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Area'**
  String get onbReviewArea;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'School'**
  String get onbReviewSchooling;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Class'**
  String get onbReviewGrade;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Home languages'**
  String get onbReviewLanguages;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Gender'**
  String get onbReviewGender;

  /// Review label. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Picture'**
  String get onbReviewAvatar;

  /// Optional answer left empty. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Not given'**
  String get onbNotGiven;

  /// Yes. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Yes'**
  String get onbYes;

  /// No. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'No'**
  String get onbNo;

  /// Consent line on the review screen. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Terms: {terms}. Voice: {audio}. Video: {video}. Teacher: {teacher}.'**
  String onbConsentSummary(
    String terms,
    String audio,
    String video,
    String teacher,
  );

  /// Shown after the server refused some answers. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Some answers need another look.'**
  String get onbSubmitNeedsLook;

  /// Child picker title. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Who is playing?'**
  String get pickerTitle;

  /// Opens the sibling flow. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Add a child'**
  String get pickerAddChild;

  /// Age band on a child card. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Age {from} to {to}'**
  String ageBand(String from, String to);

  /// Placeholder home for a child. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'{name} is playing'**
  String homePlaying(String name);

  /// Back to the child picker. First draft; needs native review.
  ///
  /// In en, this message translates to:
  /// **'Change child'**
  String get homeChangeChild;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'ur'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when language+script codes are specified.
  switch (locale.languageCode) {
    case 'ur':
      {
        switch (locale.scriptCode) {
          case 'Latn':
            return AppLocalizationsUrLatn();
        }
        break;
      }
  }

  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'ur':
      return AppLocalizationsUr();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}

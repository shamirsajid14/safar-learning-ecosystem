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

  /// No description provided for @loginPhoneLabel.
  ///
  /// In en, this message translates to:
  /// **'Mobile number'**
  String get loginPhoneLabel;

  /// No description provided for @loginCodeLabel.
  ///
  /// In en, this message translates to:
  /// **'Check your messages'**
  String get loginCodeLabel;

  /// No description provided for @loginCodeField.
  ///
  /// In en, this message translates to:
  /// **'6-digit code'**
  String get loginCodeField;

  /// No description provided for @loginSending.
  ///
  /// In en, this message translates to:
  /// **'Sending code…'**
  String get loginSending;

  /// No description provided for @loginChecking.
  ///
  /// In en, this message translates to:
  /// **'Checking code…'**
  String get loginChecking;

  /// No description provided for @loginResend.
  ///
  /// In en, this message translates to:
  /// **'Resend code'**
  String get loginResend;

  /// No description provided for @loginResent.
  ///
  /// In en, this message translates to:
  /// **'A new code was sent. Use the latest code.'**
  String get loginResent;

  /// No description provided for @onbSaving.
  ///
  /// In en, this message translates to:
  /// **'Saving answers…'**
  String get onbSaving;

  /// No description provided for @gameComplete.
  ///
  /// In en, this message translates to:
  /// **'Activity finished'**
  String get gameComplete;

  /// No description provided for @gameStopped.
  ///
  /// In en, this message translates to:
  /// **'Activity stopped'**
  String get gameStopped;

  /// No description provided for @gamePaused.
  ///
  /// In en, this message translates to:
  /// **'Game paused'**
  String get gamePaused;

  /// No description provided for @settingsTitle.
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get settingsTitle;

  /// No description provided for @syncTitle.
  ///
  /// In en, this message translates to:
  /// **'Sync'**
  String get syncTitle;

  /// No description provided for @syncSending.
  ///
  /// In en, this message translates to:
  /// **'Syncing saved activity…'**
  String get syncSending;

  /// No description provided for @syncClear.
  ///
  /// In en, this message translates to:
  /// **'Nothing is waiting to sync on this device.'**
  String get syncClear;

  /// No description provided for @syncHeld.
  ///
  /// In en, this message translates to:
  /// **'Some activity could not be sent. It is still on this device.'**
  String get syncHeld;

  /// No description provided for @syncPending.
  ///
  /// In en, this message translates to:
  /// **'Activity is saved on this device and waiting to sync.'**
  String get syncPending;

  /// No description provided for @syncNow.
  ///
  /// In en, this message translates to:
  /// **'Sync now'**
  String get syncNow;

  /// No description provided for @syncUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Safar couldn’t sync. Your activity is still on this device.'**
  String get syncUnavailable;

  /// No description provided for @loadingLabel.
  ///
  /// In en, this message translates to:
  /// **'Loading…'**
  String get loadingLabel;

  /// No description provided for @todayNext.
  ///
  /// In en, this message translates to:
  /// **'Up next'**
  String get todayNext;

  /// No description provided for @todayStartConflict.
  ///
  /// In en, this message translates to:
  /// **'This start request conflicts with an earlier one. Ask a guardian for help.'**
  String get todayStartConflict;

  /// No description provided for @todayPlan.
  ///
  /// In en, this message translates to:
  /// **'Practice plan'**
  String get todayPlan;

  /// No description provided for @pondInstructions.
  ///
  /// In en, this message translates to:
  /// **'Tap when you see a fish. If you see a leaf, wait quietly for the next picture.'**
  String get pondInstructions;

  /// No description provided for @pondFish.
  ///
  /// In en, this message translates to:
  /// **'Fish'**
  String get pondFish;

  /// No description provided for @pondLeaf.
  ///
  /// In en, this message translates to:
  /// **'Leaf'**
  String get pondLeaf;

  /// No description provided for @wordInstructions.
  ///
  /// In en, this message translates to:
  /// **'Listen to a word in English, then tap the picture that matches it.'**
  String get wordInstructions;

  /// No description provided for @wordListen.
  ///
  /// In en, this message translates to:
  /// **'Listen'**
  String get wordListen;

  /// No description provided for @wordAudioError.
  ///
  /// In en, this message translates to:
  /// **'The word could not play. Tap Listen to try again.'**
  String get wordAudioError;

  /// No description provided for @wordCat.
  ///
  /// In en, this message translates to:
  /// **'Cat'**
  String get wordCat;

  /// No description provided for @wordBat.
  ///
  /// In en, this message translates to:
  /// **'Bat'**
  String get wordBat;

  /// No description provided for @wordCoat.
  ///
  /// In en, this message translates to:
  /// **'Coat'**
  String get wordCoat;

  /// No description provided for @wordGoat.
  ///
  /// In en, this message translates to:
  /// **'Goat'**
  String get wordGoat;

  /// No description provided for @wordBear.
  ///
  /// In en, this message translates to:
  /// **'Bear'**
  String get wordBear;

  /// No description provided for @wordPear.
  ///
  /// In en, this message translates to:
  /// **'Pear'**
  String get wordPear;

  /// No description provided for @wordChair.
  ///
  /// In en, this message translates to:
  /// **'Chair'**
  String get wordChair;

  /// No description provided for @wordHair.
  ///
  /// In en, this message translates to:
  /// **'Hair'**
  String get wordHair;

  /// No description provided for @wordLight.
  ///
  /// In en, this message translates to:
  /// **'Light'**
  String get wordLight;

  /// No description provided for @wordKite.
  ///
  /// In en, this message translates to:
  /// **'Kite'**
  String get wordKite;

  /// No description provided for @viewProgress.
  ///
  /// In en, this message translates to:
  /// **'View progress'**
  String get viewProgress;

  /// No description provided for @week1ProgressTitle.
  ///
  /// In en, this message translates to:
  /// **'Week 1 progress'**
  String get week1ProgressTitle;

  /// No description provided for @week1NoDays.
  ///
  /// In en, this message translates to:
  /// **'No days completed yet.'**
  String get week1NoDays;

  /// No description provided for @week1Day.
  ///
  /// In en, this message translates to:
  /// **'Day {day}'**
  String week1Day(int day);

  /// No description provided for @week1Complete.
  ///
  /// In en, this message translates to:
  /// **'Complete'**
  String get week1Complete;

  /// No description provided for @week1NotComplete.
  ///
  /// In en, this message translates to:
  /// **'Not completed yet'**
  String get week1NotComplete;

  /// No description provided for @onbSchoolNotFound.
  ///
  /// In en, this message translates to:
  /// **'That school is no longer available. Choose another or enter its name.'**
  String get onbSchoolNotFound;

  /// No description provided for @todayTitle.
  ///
  /// In en, this message translates to:
  /// **'Today'**
  String get todayTitle;

  /// No description provided for @todayDayOfTotal.
  ///
  /// In en, this message translates to:
  /// **'Day {day} of {total}'**
  String todayDayOfTotal(int day, int total);

  /// No description provided for @todayRecheck.
  ///
  /// In en, this message translates to:
  /// **'Check-in activities'**
  String get todayRecheck;

  /// No description provided for @todayNoActivities.
  ///
  /// In en, this message translates to:
  /// **'There are no activities to play right now.'**
  String get todayNoActivities;

  /// No description provided for @todayReoffers.
  ///
  /// In en, this message translates to:
  /// **'Try again if you like'**
  String get todayReoffers;

  /// No description provided for @todayPlaceholder.
  ///
  /// In en, this message translates to:
  /// **'This activity is coming soon.'**
  String get todayPlaceholder;

  /// No description provided for @todayPlay.
  ///
  /// In en, this message translates to:
  /// **'Play'**
  String get todayPlay;

  /// No description provided for @todayContinue.
  ///
  /// In en, this message translates to:
  /// **'Continue'**
  String get todayContinue;

  /// No description provided for @todaySkip.
  ///
  /// In en, this message translates to:
  /// **'Skip for now'**
  String get todaySkip;

  /// No description provided for @todayFinish.
  ///
  /// In en, this message translates to:
  /// **'Finish session'**
  String get todayFinish;

  /// No description provided for @todaySaved.
  ///
  /// In en, this message translates to:
  /// **'Saved on this device. Waiting to sync.'**
  String get todaySaved;

  /// No description provided for @todayMoodBefore.
  ///
  /// In en, this message translates to:
  /// **'How do you feel before playing?'**
  String get todayMoodBefore;

  /// No description provided for @todayMoodAfter.
  ///
  /// In en, this message translates to:
  /// **'How do you feel after playing?'**
  String get todayMoodAfter;

  /// No description provided for @todayMoodSkip.
  ///
  /// In en, this message translates to:
  /// **'Skip check-in'**
  String get todayMoodSkip;

  /// No description provided for @moodVeryLow.
  ///
  /// In en, this message translates to:
  /// **'Very low'**
  String get moodVeryLow;

  /// No description provided for @moodLow.
  ///
  /// In en, this message translates to:
  /// **'Low'**
  String get moodLow;

  /// No description provided for @moodOkay.
  ///
  /// In en, this message translates to:
  /// **'Okay'**
  String get moodOkay;

  /// No description provided for @moodGood.
  ///
  /// In en, this message translates to:
  /// **'Good'**
  String get moodGood;

  /// No description provided for @moodVeryGood.
  ///
  /// In en, this message translates to:
  /// **'Very good'**
  String get moodVeryGood;

  /// No description provided for @starsTitle.
  ///
  /// In en, this message translates to:
  /// **'Stars, not clouds'**
  String get starsTitle;

  /// No description provided for @starsInstructions.
  ///
  /// In en, this message translates to:
  /// **'Tap the star. Wait when you see a cloud.'**
  String get starsInstructions;

  /// No description provided for @starsReady.
  ///
  /// In en, this message translates to:
  /// **'Start game'**
  String get starsReady;

  /// No description provided for @starsStop.
  ///
  /// In en, this message translates to:
  /// **'Stop for now'**
  String get starsStop;

  /// No description provided for @starsEffort.
  ///
  /// In en, this message translates to:
  /// **'Thanks for giving it a try!'**
  String get starsEffort;

  /// No description provided for @starsStar.
  ///
  /// In en, this message translates to:
  /// **'Star'**
  String get starsStar;

  /// No description provided for @starsCloud.
  ///
  /// In en, this message translates to:
  /// **'Cloud'**
  String get starsCloud;

  /// No description provided for @starsWait.
  ///
  /// In en, this message translates to:
  /// **'Get ready'**
  String get starsWait;

  /// No description provided for @starsStorageError.
  ///
  /// In en, this message translates to:
  /// **'The response could not be saved. Try saving it again.'**
  String get starsStorageError;

  /// No description provided for @todayDone.
  ///
  /// In en, this message translates to:
  /// **'Done for now'**
  String get todayDone;

  /// No description provided for @todayBack.
  ///
  /// In en, this message translates to:
  /// **'Back to activities'**
  String get todayBack;

  /// No description provided for @activitySensory.
  ///
  /// In en, this message translates to:
  /// **'Comfort settings'**
  String get activitySensory;

  /// No description provided for @activityWhichWord.
  ///
  /// In en, this message translates to:
  /// **'Which word?'**
  String get activityWhichWord;

  /// No description provided for @activityPond.
  ///
  /// In en, this message translates to:
  /// **'Watch the pond'**
  String get activityPond;

  /// No description provided for @activityFollow.
  ///
  /// In en, this message translates to:
  /// **'Follow the instructions'**
  String get activityFollow;

  /// No description provided for @activityCopy.
  ///
  /// In en, this message translates to:
  /// **'Copy the pattern'**
  String get activityCopy;

  /// No description provided for @activityStory.
  ///
  /// In en, this message translates to:
  /// **'Story and questions'**
  String get activityStory;

  /// No description provided for @activityRead.
  ///
  /// In en, this message translates to:
  /// **'Read and answer'**
  String get activityRead;

  /// No description provided for @activitySpeak.
  ///
  /// In en, this message translates to:
  /// **'Say this line'**
  String get activitySpeak;

  /// No description provided for @activityPicture.
  ///
  /// In en, this message translates to:
  /// **'Name the picture'**
  String get activityPicture;

  /// No description provided for @activityRetell.
  ///
  /// In en, this message translates to:
  /// **'Retell the story'**
  String get activityRetell;

  /// No description provided for @activityFeel.
  ///
  /// In en, this message translates to:
  /// **'How do they feel?'**
  String get activityFeel;

  /// No description provided for @activityWhat.
  ///
  /// In en, this message translates to:
  /// **'What would you do?'**
  String get activityWhat;

  /// No description provided for @activityOops.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get activityOops;

  /// No description provided for @activityLevel.
  ///
  /// In en, this message translates to:
  /// **'Choose a level'**
  String get activityLevel;

  /// No description provided for @activityAbout.
  ///
  /// In en, this message translates to:
  /// **'About me'**
  String get activityAbout;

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
  /// **'Save and finish'**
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
  /// **'Safar uses your answers to choose activities for your child. You can review these choices before you save.'**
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

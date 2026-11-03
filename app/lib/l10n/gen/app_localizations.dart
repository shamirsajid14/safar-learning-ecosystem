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

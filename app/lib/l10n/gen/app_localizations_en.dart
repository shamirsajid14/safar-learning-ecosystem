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
}

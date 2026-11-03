// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Urdu (`ur`).
class AppLocalizationsUr extends AppLocalizations {
  AppLocalizationsUr([String locale = 'ur']) : super(locale);

  @override
  String get appTitle => 'سفر';

  @override
  String get languageLabel => 'زبان';

  @override
  String get languageEnglish => 'English';

  @override
  String get languageUrdu => 'اردو';

  @override
  String get languageRomanUrdu => 'Roman Urdu';

  @override
  String get loginTitle => 'سائن اِن';

  @override
  String get loginPhonePrompt => 'آپ کا فون نمبر';

  @override
  String get loginPhoneInvalid =>
      'براہِ کرم پاکستانی موبائل نمبر لکھیں، جیسے 0300 1234567۔';

  @override
  String get loginSendCode => 'مجھے کوڈ بھیجیں';

  @override
  String loginCodePrompt(String phone) {
    return 'وہ 6 ہندسوں کا کوڈ لکھیں جو ہم نے $phone پر بھیجا ہے';
  }

  @override
  String get loginCodeInvalid => 'کوڈ 6 ہندسوں کا ہوتا ہے۔';

  @override
  String get loginVerify => 'سائن اِن کریں';

  @override
  String get loginChangeNumber => 'دوسرا نمبر استعمال کریں';

  @override
  String get loginWrongCode =>
      'یہ کوڈ نہیں چلا۔ براہِ کرم دیکھ کر دوبارہ لکھیں۔';

  @override
  String get loginTooManyRequests =>
      'بہت زیادہ کوڈ مانگے گئے ہیں۔ براہِ کرم چند منٹ انتظار کر کے دوبارہ کوشش کریں۔';

  @override
  String loginDevCode(String code) {
    return 'ڈیولپمنٹ کوڈ: $code';
  }

  @override
  String get errorNoConnection =>
      'ابھی سفر سے رابطہ نہیں ہو پا رہا۔ براہِ کرم انٹرنیٹ دیکھ کر دوبارہ کوشش کریں۔';

  @override
  String get errorGeneric => 'کچھ گڑبڑ ہو گئی۔ براہِ کرم دوبارہ کوشش کریں۔';

  @override
  String get homeSignedIn => 'آپ سائن اِن ہو گئے ہیں۔';

  @override
  String get signOut => 'سائن آؤٹ';

  @override
  String get debugQueueTitle => 'ایونٹ قطار (ڈیبگ)';

  @override
  String debugQueuePending(int count) {
    return 'بھیجنے کے منتظر: $count';
  }

  @override
  String debugQueueParked(int count) {
    return 'روکے گئے (سرور نے نہیں لیے): $count';
  }

  @override
  String debugLastSync(String result) {
    return 'آخری سنک: $result';
  }

  @override
  String get debugNever => 'ابھی نہیں';

  @override
  String get debugSyncNow => 'ابھی سنک کریں';

  @override
  String get debugChildId => 'بچے کی آئی ڈی';

  @override
  String get debugAddTestEvents => '3 ٹیسٹ ایونٹ شامل کریں';

  @override
  String get debugOpenQueue => 'ایونٹ قطار';
}

/// The translations for Urdu, using the Latin script (`ur_Latn`).
class AppLocalizationsUrLatn extends AppLocalizationsUr {
  AppLocalizationsUrLatn() : super('ur_Latn');

  @override
  String get appTitle => 'Safar';

  @override
  String get languageLabel => 'Zabaan';

  @override
  String get languageEnglish => 'English';

  @override
  String get languageUrdu => 'اردو';

  @override
  String get languageRomanUrdu => 'Roman Urdu';

  @override
  String get loginTitle => 'Sign in';

  @override
  String get loginPhonePrompt => 'Aap ka phone number';

  @override
  String get loginPhoneInvalid =>
      'Meharbani kar ke Pakistani mobile number likhein, jaise 0300 1234567.';

  @override
  String get loginSendCode => 'Mujhe code bhejein';

  @override
  String loginCodePrompt(String phone) {
    return 'Woh 6 hindson ka code likhein jo humne $phone par bheja hai';
  }

  @override
  String get loginCodeInvalid => 'Code 6 hindson ka hota hai.';

  @override
  String get loginVerify => 'Sign in karein';

  @override
  String get loginChangeNumber => 'Doosra number istemal karein';

  @override
  String get loginWrongCode =>
      'Yeh code nahin chala. Meharbani kar ke dekh kar dobara likhein.';

  @override
  String get loginTooManyRequests =>
      'Bohat zyada code maange gaye hain. Thori der intezar kar ke dobara koshish karein.';

  @override
  String loginDevCode(String code) {
    return 'Development code: $code';
  }

  @override
  String get errorNoConnection =>
      'Abhi Safar se rabta nahin ho pa raha. Internet dekh kar dobara koshish karein.';

  @override
  String get errorGeneric => 'Kuch garbar ho gayi. Dobara koshish karein.';

  @override
  String get homeSignedIn => 'Aap sign in ho gaye hain.';

  @override
  String get signOut => 'Sign out';

  @override
  String get debugQueueTitle => 'Event queue (debug)';

  @override
  String debugQueuePending(int count) {
    return 'Bhejne ke muntazir: $count';
  }

  @override
  String debugQueueParked(int count) {
    return 'Roke gaye (server ne nahin liye): $count';
  }

  @override
  String debugLastSync(String result) {
    return 'Aakhri sync: $result';
  }

  @override
  String get debugNever => 'abhi nahin';

  @override
  String get debugSyncNow => 'Abhi sync karein';

  @override
  String get debugChildId => 'Bachay ki ID';

  @override
  String get debugAddTestEvents => '3 test events shamil karein';

  @override
  String get debugOpenQueue => 'Event queue';
}

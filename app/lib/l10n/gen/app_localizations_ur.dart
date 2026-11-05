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

  @override
  String onbProgress(int current, int total) {
    return 'سوال $current از $total';
  }

  @override
  String get onbBack => 'واپس';

  @override
  String get onbNext => 'آگے';

  @override
  String get onbSkip => 'چھوڑ دیں';

  @override
  String get onbSubmit => 'مکمل کریں';

  @override
  String get onbAddChildTitle => 'بچہ شامل کریں';

  @override
  String get onbOptionsFailed =>
      'ابھی انتخاب لوڈ نہیں ہو رہے۔ براہِ کرم انٹرنیٹ دیکھیں۔';

  @override
  String get tryAgain => 'دوبارہ کوشش کریں';

  @override
  String get onbChoiceRequired => 'براہِ کرم ایک چنیں۔';

  @override
  String get onbConsentTitle => 'شروع کرنے سے پہلے';

  @override
  String get onbConsentIntro =>
      'سفر آپ کے جوابات صرف آپ کے بچے کے لیے سرگرمیاں چننے میں استعمال کرتا ہے۔ آپ یہ انتخاب بعد میں سیٹنگز میں بدل سکتے ہیں۔';

  @override
  String get onbConsentTerms =>
      'میں سفر کی شرائطِ استعمال اور رازداری کے نوٹس سے متفق ہوں';

  @override
  String get onbConsentTermsHelp =>
      'ضروری ہے۔ آپ کے بچے کی معلومات محفوظ رکھی جاتی ہیں اور آپ کی اجازت کے بغیر کسی کو نہیں دی جاتیں۔';

  @override
  String get onbConsentAudio => 'آواز کی ریکارڈنگ';

  @override
  String get onbConsentAudioHelp =>
      'کچھ سرگرمیوں میں بچے کو بولنا ہوتا ہے۔ کیا سفر یہ ریکارڈنگ رکھ سکتا ہے؟ اگر آپ منع کریں تو بچہ باقی سب کچھ پھر بھی کھیل سکتا ہے۔';

  @override
  String get onbConsentVideo => 'ویڈیو';

  @override
  String get onbConsentVideoHelp =>
      'کیا سفر کیمرے والی سرگرمیوں کی مختصر ویڈیوز رکھ سکتا ہے؟ آپ منع کر سکتے ہیں۔';

  @override
  String get onbConsentTeacher => 'استاد کے ساتھ شیئر کریں';

  @override
  String get onbConsentTeacherHelp =>
      'جس استاد کو آپ دعوت دیں، وہ دیکھ سکے کہ آپ کا بچہ کیسا کر رہا ہے۔ استاد آپ بعد میں چنیں گے۔';

  @override
  String get onbConsentTermsRequired =>
      'آگے بڑھنے کے لیے براہِ کرم شرائط سے اتفاق کریں۔';

  @override
  String get onbGuardianTitle => 'آپ کے بارے میں';

  @override
  String get onbGuardianName => 'آپ کا نام';

  @override
  String get onbGuardianRelationship => 'آپ بچے کے کیا لگتے ہیں؟';

  @override
  String get onbGuardianNameRequired => 'براہِ کرم اپنا نام لکھیں۔';

  @override
  String get relMother => 'والدہ';

  @override
  String get relFather => 'والد';

  @override
  String get relGuardian => 'سرپرست';

  @override
  String get relTeacher => 'استاد';

  @override
  String get onbChildNameTitle => 'آپ کے بچے کا نام یا پیار کا نام کیا ہے؟';

  @override
  String get onbChildNameRequired => 'براہِ کرم نام یا پیار کا نام لکھیں۔';

  @override
  String get onbDobTitle => 'آپ کا بچہ کب پیدا ہوا؟';

  @override
  String get onbDobHelp => 'سفر 5 سے 12 سال کے بچوں کے لیے بنایا گیا ہے۔';

  @override
  String get onbDobPick => 'تاریخ چنیں';

  @override
  String get onbDobChange => 'تاریخ بدلیں';

  @override
  String get onbDobRequired => 'براہِ کرم تاریخِ پیدائش چنیں۔';

  @override
  String get onbDobOutOfRange =>
      'سفر 5 سے 12 سال کے بچوں کے لیے ہے، اس لیے یہ تاریخ استعمال نہیں ہو سکتی۔ براہِ کرم دیکھ لیں۔';

  @override
  String get onbAreaTitle => 'آپ کہاں رہتے ہیں؟';

  @override
  String get areaKarachi => 'کراچی';

  @override
  String get areaLahore => 'لاہور';

  @override
  String get areaIslamabad => 'اسلام آباد';

  @override
  String get areaRawalpindi => 'راولپنڈی';

  @override
  String get areaFaisalabad => 'فیصل آباد';

  @override
  String get areaMultan => 'ملتان';

  @override
  String get areaPeshawar => 'پشاور';

  @override
  String get areaQuetta => 'کوئٹہ';

  @override
  String get areaOther => 'کہیں اور';

  @override
  String get onbSchoolingTitle => 'کیا آپ کا بچہ اسکول جاتا ہے؟';

  @override
  String get schoolingSchool => 'جی ہاں، اسکول جاتا ہے';

  @override
  String get schoolingHome => 'نہیں، گھر پر پڑھتا ہے';

  @override
  String get onbSchoolTitle => 'کون سا اسکول؟';

  @override
  String get onbSchoolSearch => 'اسکول کا نام لکھ کر تلاش کریں';

  @override
  String get onbSchoolNoResults => 'اس نام کا کوئی اسکول نہیں ملا۔';

  @override
  String get onbSchoolNotListed => 'میرے بچے کا اسکول فہرست میں نہیں ہے';

  @override
  String get onbSchoolBackToSearch => 'فہرست میں تلاش کریں';

  @override
  String get onbSchoolNewName => 'اسکول کا نام';

  @override
  String get onbSchoolRequired => 'براہِ کرم اسکول چنیں یا اس کا نام لکھیں۔';

  @override
  String get onbGradeTitle => 'آپ کا بچہ کس جماعت میں ہے؟';

  @override
  String get gradePlaygroup => 'پلے گروپ';

  @override
  String get gradeNursery => 'نرسری';

  @override
  String get gradePrep => 'پریپ';

  @override
  String gradeClass(String number) {
    return 'جماعت $number';
  }

  @override
  String get onbLanguagesTitle => 'گھر میں کون سی زبانیں بولی جاتی ہیں؟';

  @override
  String get onbLanguagesHelp => 'جتنی بھی ہوں، سب چنیں۔';

  @override
  String get onbLanguagesRequired => 'براہِ کرم کم از کم ایک چنیں۔';

  @override
  String get langUrdu => 'اردو';

  @override
  String get langEnglish => 'انگریزی';

  @override
  String get langPunjabi => 'پنجابی';

  @override
  String get langPashto => 'پشتو';

  @override
  String get langSindhi => 'سندھی';

  @override
  String get langOther => 'کوئی اور زبان';

  @override
  String get onbGenderTitle => 'آپ کا بچہ';

  @override
  String get onbOptionalHelp => 'آپ یہ سوال چھوڑ سکتے ہیں۔';

  @override
  String get genderMale => 'لڑکا';

  @override
  String get genderFemale => 'لڑکی';

  @override
  String get genderOther => 'دیگر';

  @override
  String get genderPreferNot => 'نہیں بتانا چاہتے';

  @override
  String get onbAvatarTitle => 'اپنے بچے کے لیے ایک تصویر چنیں';

  @override
  String get onbAvatarHelp => 'بچہ اسے بعد میں خود چن یا بدل سکتا ہے۔';

  @override
  String get avatarFox => 'لومڑی';

  @override
  String get avatarOwl => 'الو';

  @override
  String get avatarPanda => 'پانڈا';

  @override
  String get avatarRobot => 'روبوٹ';

  @override
  String get avatarStar => 'ستارہ';

  @override
  String get onbReviewTitle => 'اپنے جوابات دیکھ لیں';

  @override
  String get onbReviewEdit => 'بدلیں';

  @override
  String get onbReviewPhone => 'آپ کا فون';

  @override
  String get onbReviewConsent => 'اجازتیں';

  @override
  String get onbReviewGuardian => 'آپ';

  @override
  String get onbReviewChild => 'بچہ';

  @override
  String get onbReviewDob => 'تاریخِ پیدائش';

  @override
  String get onbReviewArea => 'علاقہ';

  @override
  String get onbReviewSchooling => 'اسکول';

  @override
  String get onbReviewGrade => 'جماعت';

  @override
  String get onbReviewLanguages => 'گھر کی زبانیں';

  @override
  String get onbReviewGender => 'جنس';

  @override
  String get onbReviewAvatar => 'تصویر';

  @override
  String get onbNotGiven => 'نہیں بتایا';

  @override
  String get onbYes => 'ہاں';

  @override
  String get onbNo => 'نہیں';

  @override
  String onbConsentSummary(
    String terms,
    String audio,
    String video,
    String teacher,
  ) {
    return 'شرائط: $terms۔ آواز: $audio۔ ویڈیو: $video۔ استاد: $teacher۔';
  }

  @override
  String get onbSubmitNeedsLook => 'کچھ جوابات دوبارہ دیکھنے ہیں۔';

  @override
  String get pickerTitle => 'کون کھیل رہا ہے؟';

  @override
  String get pickerAddChild => 'بچہ شامل کریں';

  @override
  String ageBand(String from, String to) {
    return 'عمر $from سے $to';
  }

  @override
  String homePlaying(String name) {
    return '$name کھیل رہا ہے';
  }

  @override
  String get homeChangeChild => 'بچہ بدلیں';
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

  @override
  String onbProgress(int current, int total) {
    return 'Sawal $current / $total';
  }

  @override
  String get onbBack => 'Wapas';

  @override
  String get onbNext => 'Aagay';

  @override
  String get onbSkip => 'Chhor dein';

  @override
  String get onbSubmit => 'Mukammal karein';

  @override
  String get onbAddChildTitle => 'Bacha shamil karein';

  @override
  String get onbOptionsFailed =>
      'Abhi intikhab load nahin ho rahe. Internet dekh lein.';

  @override
  String get tryAgain => 'Dobara koshish karein';

  @override
  String get onbChoiceRequired => 'Meharbani kar ke aik chunein.';

  @override
  String get onbConsentTitle => 'Shuru karne se pehle';

  @override
  String get onbConsentIntro =>
      'Safar aap ke jawabat sirf aap ke bachay ke liye sargarmiyan chunne mein istemal karta hai. Aap yeh intikhab baad mein settings mein badal sakte hain.';

  @override
  String get onbConsentTerms =>
      'Main Safar ki sharait-e-istemal aur raazdari ke notice se muttafiq hoon';

  @override
  String get onbConsentTermsHelp =>
      'Zaroori hai. Aap ke bachay ki maloomat mehfooz rakhi jati hain aur aap ki ijazat ke baghair kisi ko nahin di jatin.';

  @override
  String get onbConsentAudio => 'Awaz ki recording';

  @override
  String get onbConsentAudioHelp =>
      'Kuch sargarmiyon mein bachay ko bolna hota hai. Kya Safar yeh recording rakh sakta hai? Agar aap mana karein to bacha baqi sab kuch phir bhi khel sakta hai.';

  @override
  String get onbConsentVideo => 'Video';

  @override
  String get onbConsentVideoHelp =>
      'Kya Safar camera wali sargarmiyon ki mukhtasar videos rakh sakta hai? Aap mana kar sakte hain.';

  @override
  String get onbConsentTeacher => 'Ustad ke sath share karein';

  @override
  String get onbConsentTeacherHelp =>
      'Jis ustad ko aap dawat dein, woh dekh sake ke aap ka bacha kaisa kar raha hai. Ustad aap baad mein chunein ge.';

  @override
  String get onbConsentTermsRequired =>
      'Aagay barhne ke liye meharbani kar ke sharait se ittifaq karein.';

  @override
  String get onbGuardianTitle => 'Aap ke baare mein';

  @override
  String get onbGuardianName => 'Aap ka naam';

  @override
  String get onbGuardianRelationship => 'Aap bachay ke kya lagte hain?';

  @override
  String get onbGuardianNameRequired => 'Meharbani kar ke apna naam likhein.';

  @override
  String get relMother => 'Walida';

  @override
  String get relFather => 'Walid';

  @override
  String get relGuardian => 'Sarparast';

  @override
  String get relTeacher => 'Ustad';

  @override
  String get onbChildNameTitle =>
      'Aap ke bachay ka naam ya pyaar ka naam kya hai?';

  @override
  String get onbChildNameRequired =>
      'Meharbani kar ke naam ya pyaar ka naam likhein.';

  @override
  String get onbDobTitle => 'Aap ka bacha kab paida hua?';

  @override
  String get onbDobHelp =>
      'Safar 5 se 12 saal ke bachon ke liye banaya gaya hai.';

  @override
  String get onbDobPick => 'Tareekh chunein';

  @override
  String get onbDobChange => 'Tareekh badlein';

  @override
  String get onbDobRequired => 'Meharbani kar ke tareekh-e-paidaish chunein.';

  @override
  String get onbDobOutOfRange =>
      'Safar 5 se 12 saal ke bachon ke liye hai, is liye yeh tareekh istemal nahin ho sakti. Meharbani kar ke dekh lein.';

  @override
  String get onbAreaTitle => 'Aap kahan rehte hain?';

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
  String get areaOther => 'Kahin aur';

  @override
  String get onbSchoolingTitle => 'Kya aap ka bacha school jata hai?';

  @override
  String get schoolingSchool => 'Ji haan, school jata hai';

  @override
  String get schoolingHome => 'Nahin, ghar par parhta hai';

  @override
  String get onbSchoolTitle => 'Kaun sa school?';

  @override
  String get onbSchoolSearch => 'School ka naam likh kar talash karein';

  @override
  String get onbSchoolNoResults => 'Is naam ka koi school nahin mila.';

  @override
  String get onbSchoolNotListed => 'Mere bachay ka school list mein nahin hai';

  @override
  String get onbSchoolBackToSearch => 'List mein talash karein';

  @override
  String get onbSchoolNewName => 'School ka naam';

  @override
  String get onbSchoolRequired =>
      'Meharbani kar ke school chunein ya us ka naam likhein.';

  @override
  String get onbGradeTitle => 'Aap ka bacha kis jamaat mein hai?';

  @override
  String get gradePlaygroup => 'Playgroup';

  @override
  String get gradeNursery => 'Nursery';

  @override
  String get gradePrep => 'Prep';

  @override
  String gradeClass(String number) {
    return 'Jamaat $number';
  }

  @override
  String get onbLanguagesTitle => 'Ghar mein kaun si zabanein boli jati hain?';

  @override
  String get onbLanguagesHelp => 'Jitni bhi hon, sab chunein.';

  @override
  String get onbLanguagesRequired => 'Meharbani kar ke kam az kam aik chunein.';

  @override
  String get langUrdu => 'Urdu';

  @override
  String get langEnglish => 'Angrezi';

  @override
  String get langPunjabi => 'Punjabi';

  @override
  String get langPashto => 'Pashto';

  @override
  String get langSindhi => 'Sindhi';

  @override
  String get langOther => 'Koi aur zaban';

  @override
  String get onbGenderTitle => 'Aap ka bacha';

  @override
  String get onbOptionalHelp => 'Aap yeh sawal chhor sakte hain.';

  @override
  String get genderMale => 'Larka';

  @override
  String get genderFemale => 'Larki';

  @override
  String get genderOther => 'Deegar';

  @override
  String get genderPreferNot => 'Nahin batana chahte';

  @override
  String get onbAvatarTitle => 'Apne bachay ke liye aik tasveer chunein';

  @override
  String get onbAvatarHelp =>
      'Bacha isay baad mein khud chun ya badal sakta hai.';

  @override
  String get avatarFox => 'Lomri';

  @override
  String get avatarOwl => 'Ullu';

  @override
  String get avatarPanda => 'Panda';

  @override
  String get avatarRobot => 'Robot';

  @override
  String get avatarStar => 'Sitara';

  @override
  String get onbReviewTitle => 'Apne jawabat dekh lein';

  @override
  String get onbReviewEdit => 'Badlein';

  @override
  String get onbReviewPhone => 'Aap ka phone';

  @override
  String get onbReviewConsent => 'Ijazatein';

  @override
  String get onbReviewGuardian => 'Aap';

  @override
  String get onbReviewChild => 'Bacha';

  @override
  String get onbReviewDob => 'Tareekh-e-paidaish';

  @override
  String get onbReviewArea => 'Ilaqa';

  @override
  String get onbReviewSchooling => 'School';

  @override
  String get onbReviewGrade => 'Jamaat';

  @override
  String get onbReviewLanguages => 'Ghar ki zabanein';

  @override
  String get onbReviewGender => 'Jins';

  @override
  String get onbReviewAvatar => 'Tasveer';

  @override
  String get onbNotGiven => 'Nahin bataya';

  @override
  String get onbYes => 'Haan';

  @override
  String get onbNo => 'Nahin';

  @override
  String onbConsentSummary(
    String terms,
    String audio,
    String video,
    String teacher,
  ) {
    return 'Sharait: $terms. Awaz: $audio. Video: $video. Ustad: $teacher.';
  }

  @override
  String get onbSubmitNeedsLook => 'Kuch jawabat dobara dekhne hain.';

  @override
  String get pickerTitle => 'Kaun khel raha hai?';

  @override
  String get pickerAddChild => 'Bacha shamil karein';

  @override
  String ageBand(String from, String to) {
    return 'Umar $from se $to';
  }

  @override
  String homePlaying(String name) {
    return '$name khel raha hai';
  }

  @override
  String get homeChangeChild => 'Bacha badlein';
}

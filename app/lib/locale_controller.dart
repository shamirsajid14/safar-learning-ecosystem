import 'package:flutter/widgets.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// The three UI languages (D1).
///
/// Roman Urdu is its own locale, `ur_Latn`, not a variant of `ur`: it is a different
/// script with its own strings and runs left-to-right, while Urdu script runs
/// right-to-left. Keeping the language code `ur` means anything keyed on language
/// (voice lines, which are the same spoken Urdu) is shared, and the script code
/// picks the strings and the text direction.
enum AppLanguage {
  english(Locale('en')),
  urdu(Locale('ur')),
  romanUrdu(Locale.fromSubtags(languageCode: 'ur', scriptCode: 'Latn'));

  const AppLanguage(this.locale);
  final Locale locale;

  /// Flutter derives text direction from the language code, which would make Roman
  /// Urdu right-to-left; this is the direction the app enforces instead.
  TextDirection get textDirection =>
      this == AppLanguage.urdu ? TextDirection.rtl : TextDirection.ltr;

  String get storageValue => name;

  static AppLanguage fromStorage(String? value) => AppLanguage.values
      .firstWhere((l) => l.name == value, orElse: () => AppLanguage.english);
}

/// Simple key-value store for the chosen language. Tests use [MemoryLanguageStore].
abstract class LanguageStore {
  Future<String?> read();
  Future<void> write(String value);
}

class SecureLanguageStore implements LanguageStore {
  const SecureLanguageStore([this._storage = const FlutterSecureStorage()]);

  static const _key = 'safar.language';
  final FlutterSecureStorage _storage;

  @override
  Future<String?> read() => _storage.read(key: _key);

  @override
  Future<void> write(String value) => _storage.write(key: _key, value: value);
}

class MemoryLanguageStore implements LanguageStore {
  String? value;

  @override
  Future<String?> read() async => value;

  @override
  Future<void> write(String value) async => this.value = value;
}

class LocaleController extends ChangeNotifier {
  LocaleController({
    required this.store,
    AppLanguage initial = AppLanguage.english,
  }) : _language = initial;

  final LanguageStore store;
  AppLanguage _language;
  bool _chosen = false;

  AppLanguage get language => _language;

  /// Someone picked a language with the switch (now or on an earlier run).
  bool get hasChosen => _chosen;

  Future<void> load() async {
    final stored = await store.read();
    _chosen = stored != null;
    _language = AppLanguage.fromStorage(stored);
    notifyListeners();
  }

  Future<void> set(AppLanguage language) async {
    _language = language;
    _chosen = true;
    notifyListeners();
    await store.write(language.storageValue);
  }

  /// After onboarding: if nobody has chosen a language yet, use the home languages.
  /// Urdu at home means Urdu script; otherwise English at home means English;
  /// anything else leaves the language as it is.
  Future<void> suggestFromHomeLanguages(List<String> homeLanguages) async {
    if (_chosen) return;
    final AppLanguage? pick = homeLanguages.contains('urdu')
        ? AppLanguage.urdu
        : homeLanguages.contains('english')
        ? AppLanguage.english
        : null;
    if (pick != null) await set(pick);
  }
}

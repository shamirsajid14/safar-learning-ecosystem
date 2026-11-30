// Foundations slice on a device or emulator, against a real local backend:
//
//   flutter test integration_test/foundations_test.dart -d <emulator> \
//     --dart-define=API_DEV_PORT=8000
//
// Uses the real secure storage and an on-device SQLite queue. The flow itself is in
// foundations_flow.dart.
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:path/path.dart' as p;
import 'package:safar/auth/token_store.dart';
import 'package:safar/config.dart';
import 'package:safar/locale_controller.dart';
import 'package:safar/main.dart';
import 'package:safar/onboarding/onboarding_store.dart';
import 'package:sqflite/sqflite.dart';

import 'foundations_flow.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('login, onboard a test child, queue and sync events', (
    tester,
  ) async {
    final tokens = SecureTokenStore();
    await tokens.clear();
    final dbPath = p.join(await getDatabasesPath(), 'it_event_queue.db');
    await deleteDatabase(dbPath);

    final onboarding = SecureOnboardingStore();
    await onboarding.clearAll();
    final services = await createServices(
      AppConfig.fromEnvironment(),
      tokenStore: tokens,
      languageStore: MemoryLanguageStore(),
      onboardingStore: onboarding,
      queueDbPath: dbPath,
    );
    await runFoundationsFlow(tester, services);

    await services.queue!.store.close();
    await tokens.clear();
  });
}

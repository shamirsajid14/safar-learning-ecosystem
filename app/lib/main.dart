import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import 'api/api_client.dart';
import 'app.dart';
import 'auth/auth_controller.dart';
import 'auth/token_store.dart';
import 'config.dart';
import 'events/event_queue.dart';
import 'events/event_store.dart';
import 'locale_controller.dart';
import 'services.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final services = await createServices(AppConfig.fromEnvironment());
  runApp(SafarApp(services: services));
}

/// Builds the app's services. Shared by `main` and the integration test.
Future<Services> createServices(
  AppConfig config, {
  TokenStore? tokenStore,
  LanguageStore? languageStore,
  String? queueDbPath,
}) async {
  final tokens = tokenStore ?? SecureTokenStore();
  late final AuthController auth;
  final api = ApiClient(
    baseUrl: config.apiBaseUrl,
    tokenStore: tokens,
    onSessionEnded: () => auth.handleSessionEnded(),
  );
  auth = AuthController(api: api, tokenStore: tokens);
  final locale = LocaleController(
    store: languageStore ?? const SecureLanguageStore(),
  );
  await locale.load();

  EventQueue? queue;
  if (!kIsWeb) {
    final path =
        queueDbPath ?? p.join(await getDatabasesPath(), 'event_queue.db');
    queue = EventQueue(
      store: await EventStore.open(path),
      send: api.postEventBatch,
    );
    // Sync whenever someone is signed in; events wait on the device otherwise.
    auth.addListener(() {
      if (auth.status == AuthStatus.signedIn) {
        queue!.start();
      } else {
        queue!.stop();
      }
    });
    await queue.refreshCounts();
  }

  await auth.restore();
  return Services(api: api, auth: auth, locale: locale, queue: queue);
}

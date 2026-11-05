import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import 'api/api_client.dart';
import 'app.dart';
import 'auth/auth_controller.dart';
import 'auth/token_store.dart';
import 'children_controller.dart';
import 'config.dart';
import 'events/event_queue.dart';
import 'events/event_store.dart';
import 'locale_controller.dart';
import 'onboarding/onboarding_store.dart';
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
  OnboardingStore? onboardingStore,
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
  final children = ChildrenController(api: api);
  final onboarding = onboardingStore ?? SecureOnboardingStore();

  connectSession(auth, children, onboarding);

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
  return Services(
    api: api,
    auth: auth,
    locale: locale,
    queue: queue,
    children: children,
    onboardingStore: onboarding,
  );
}

/// Signing in loads the children; signing out forgets them, along with any
/// onboarding draft (it holds a child's name and date of birth).
void connectSession(
  AuthController auth,
  ChildrenController children,
  OnboardingStore onboarding,
) {
  var lastStatus = auth.status;
  auth.addListener(() {
    final status = auth.status;
    if (status == lastStatus) return;
    lastStatus = status;
    if (status == AuthStatus.signedIn) {
      children.refresh();
    } else if (status == AuthStatus.signedOut) {
      children.clear();
      onboarding.clearAll();
    }
  });
}

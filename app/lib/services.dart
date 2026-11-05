import 'package:flutter/widgets.dart';

import 'api/api_client.dart';
import 'auth/auth_controller.dart';
import 'children_controller.dart';
import 'events/event_queue.dart';
import 'locale_controller.dart';
import 'onboarding/onboarding_store.dart';

/// The app's long-lived objects, made once in `main` (or a test) and handed down the
/// tree. No state-management package: these are plain `ChangeNotifier`s.
class Services {
  Services({
    required this.api,
    required this.auth,
    required this.locale,
    required this.queue,
    required this.children,
    required this.onboardingStore,
  });

  final ApiClient api;
  final AuthController auth;
  final LocaleController locale;

  /// Null on the web build: the event queue belongs to the child (tablet) app.
  final EventQueue? queue;
  final ChildrenController children;
  final OnboardingStore onboardingStore;
}

class ServicesScope extends InheritedWidget {
  const ServicesScope({
    super.key,
    required this.services,
    required super.child,
  });

  final Services services;

  static Services of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<ServicesScope>()!.services;

  @override
  bool updateShouldNotify(ServicesScope oldWidget) =>
      services != oldWidget.services;
}

// Driver for `flutter drive` runs that save screenshots (see
// integration_test/onboarding_screenshots_test.dart). Files go to
// screenshots/onboarding/, which is not committed.
import 'dart:io';

import 'package:integration_test/integration_test_driver_extended.dart';

Future<void> main() => integrationDriver(
  onScreenshot: (name, bytes, [args]) async {
    final file = File('screenshots/onboarding/$name.png');
    await file.parent.create(recursive: true);
    await file.writeAsBytes(bytes);
    return true;
  },
);

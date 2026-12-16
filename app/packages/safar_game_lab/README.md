# Safar Game Lab

This Flutter package contains the ten practice games and their shared dashboard.
Host code can import `package:safar_game_lab/safar_game_lab.dart` and render
`SafarGameLab` with an `onClose` callback to embed it in the app.

Open **Settings → Safar Game Lab** in a debug build of Safar. Game data stays
on the device, separate from assessment and scoring. Comfort settings and the
versioned event queue are follow-up integration points.

To play without a running API or signing in, run this from the host `app/`
directory using its Flutter web setup:

```sh
flutter run -d chrome --target packages/safar_game_lab/lib/main.dart
```

From this directory, run `flutter pub get`, `flutter analyze`, and `flutter test`.

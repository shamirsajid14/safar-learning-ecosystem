# Safar Game Lab

The package contains ten games and a demo dashboard. Safar launches individual
practice games from Today after Week 1. Embedded practice games report through
`PracticeGameScope` so Safar can queue versioned events against the signed-in
child's session and run. Practice activity IDs stay outside Week 1 and skill
scoring. Reopening an active practice run starts a fresh round with the same run
ID and retains previously queued or synced responses.

In a debug build of Safar, open **Settings → Safar Game Lab** for the demo
dashboard. Its telemetry and export stay on the device. To run the demo on
Chrome without an API or sign-in, run this from the host app directory:

    flutter run -d chrome --target packages/safar_game_lab/lib/main.dart

# Safar Game Lab

The package contains ten games and a standalone demo dashboard. Safar launches
individual games from Today after Week 1. Embedded games report through
`PracticeGameScope` so Safar can queue versioned events against the signed-in
child's session and run. The demo's local telemetry and export stay in the
standalone dashboard.

Practice data has its own activity IDs and stays outside Week 1 and skill
scoring. A resumed run after reopening the app starts a fresh round with the
same run ID. Previously saved responses remain queued or synced.

From this directory, run `flutter pub get`, `flutter analyze`, and `flutter test`.

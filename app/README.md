# Safar app (Flutter)

One codebase: the child app (Android tablet, D3) and, later, the dashboards (Flutter web, D5). Contract: the backend's `/openapi.json` and `docs/activity-signal-map.md`.

## Run

```bash
flutter pub get
flutter run -d <device> --dart-define=API_DEV_PORT=8000      # debug: http://10.0.2.2:<port> on the emulator, localhost on web
flutter run -d <device> --dart-define=API_BASE_URL=https://...  # any other backend
```

## Test

```bash
flutter analyze && dart format --set-exit-if-changed lib test integration_test test_e2e
flutter test                                                   # unit + widget tests, no backend
flutter test test_e2e --dart-define=E2E_API_BASE_URL=http://127.0.0.1:8000   # host, real backend
flutter test integration_test/foundations_test.dart -d <emulator> --dart-define=API_DEV_PORT=8000
```

## Layout

- `lib/api/`: dio client and typed models.
- `lib/auth/`: phone OTP sign-in state, token in secure storage.
- `lib/events/`: the offline event queue (SQLite on the tablet and secure browser storage on web), synced to `POST /events/batch`.
- `lib/l10n/`: ARB files for `en`, `ur` (Urdu script, right-to-left) and `ur_Latn` (Roman Urdu, left-to-right). Generated code is in `lib/l10n/gen/`.
- `lib/ui/`: screens.

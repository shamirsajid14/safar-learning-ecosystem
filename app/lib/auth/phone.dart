/// Mirrors the backend's `normalize_phone` (app/onboarding/validation.py), so the app
/// can refuse an obviously wrong number before a round trip. The server stays the
/// authority: it normalises and validates again.
String? normalizePakistaniMobile(String raw) {
  final digits = raw.replaceAll(RegExp(r'\D'), '');
  final String national;
  if (digits.startsWith('92')) {
    national = digits.substring(2);
  } else if (digits.startsWith('0')) {
    national = digits.substring(1);
  } else {
    national = digits;
  }
  final normalized = '+92$national';
  return RegExp(r'^\+923\d{9}$').hasMatch(normalized) ? normalized : null;
}

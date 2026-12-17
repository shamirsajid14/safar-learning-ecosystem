import 'package:flutter/widgets.dart';

/// Safar owns persistence when a game is embedded in a child session.
class PracticeGameScope extends InheritedWidget {
  const PracticeGameScope({
    super.key,
    required this.title,
    required this.instructions,
    required this.startLabel,
    required this.backLabel,
    required this.soundEnabled,
    required this.onSignal,
    required super.child,
  });

  final bool soundEnabled;
  final String title;
  final String instructions;
  final String startLabel;
  final String backLabel;
  final void Function(String type, Map<String, Object> payload) onSignal;

  static PracticeGameScope? of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<PracticeGameScope>();

  static PracticeGameScope? read(BuildContext context) =>
      context.getInheritedWidgetOfExactType<PracticeGameScope>();

  @override
  bool updateShouldNotify(PracticeGameScope oldWidget) =>
      soundEnabled != oldWidget.soundEnabled ||
      title != oldWidget.title ||
      instructions != oldWidget.instructions ||
      startLabel != oldWidget.startLabel ||
      backLabel != oldWidget.backLabel;
}

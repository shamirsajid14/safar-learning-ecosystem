import 'package:flutter/material.dart';

import '../services.dart';
import 'safar_theme.dart';

enum ActivityArt { stars, pond, words, pattern, speech }

class ClayArtwork extends StatelessWidget {
  const ClayArtwork(this.art, {super.key});

  final ActivityArt art;

  @override
  Widget build(BuildContext context) {
    final artwork = AspectRatio(
      aspectRatio: 2.6,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(23),
        child: Image.asset(
          'assets/week1_clay/${art.name}.png',
          fit: BoxFit.cover,
          excludeFromSemantics: true,
        ),
      ),
    );
    return ClayEntrance(child: artwork);
  }
}

/// A short reveal for artwork and result badges, outside timed play.
class ClayEntrance extends StatelessWidget {
  const ClayEntrance({super.key, required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.disableAnimationsOf(context) || clayCalm(context)) {
      return child;
    }
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: .96, end: 1),
      duration: const Duration(milliseconds: 260),
      curve: Curves.easeOutCubic,
      builder: (_, scale, child) => Transform.scale(scale: scale, child: child),
      child: child,
    );
  }
}

bool clayCalm(BuildContext context) =>
    ServicesScope.maybeOf(context)?.comfort.prefs.calmMode ?? false;

ThemeData clayControls(BuildContext context) {
  final theme = Theme.of(context);
  final calm = clayCalm(context);
  final filled = theme.filledButtonTheme.style ?? const ButtonStyle();
  return theme.copyWith(
    filledButtonTheme: FilledButtonThemeData(
      style: filled.copyWith(
        animationDuration: calm || MediaQuery.disableAnimationsOf(context)
            ? Duration.zero
            : const Duration(milliseconds: 140),
        backgroundColor: WidgetStateProperty.resolveWith((states) {
          if (states.contains(WidgetState.disabled)) return null;
          final base = calm ? SafarColors.sand : SafarColors.yellow;
          return states.contains(WidgetState.pressed)
              ? Color.lerp(base, SafarColors.navy, .12)
              : base;
        }),
        foregroundColor: WidgetStateProperty.resolveWith(
          (states) =>
              states.contains(WidgetState.disabled) ? null : SafarColors.navy,
        ),
        shadowColor: const WidgetStatePropertyAll(Color(0x68584F73)),
        elevation: WidgetStateProperty.resolveWith(
          (states) =>
              calm ||
                  states.contains(WidgetState.pressed) ||
                  states.contains(WidgetState.disabled)
              ? 0
              : 4,
        ),
        shape: WidgetStatePropertyAll(
          RoundedRectangleBorder(borderRadius: BorderRadius.circular(22)),
        ),
      ),
    ),
  );
}

class ClayPanel extends StatelessWidget {
  const ClayPanel({super.key, required this.child, this.padding = 18});

  final Widget child;
  final double padding;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      color: SafarColors.paper,
      borderRadius: BorderRadius.circular(28),
      border: Border.all(color: SafarColors.line),
      boxShadow: const [
        BoxShadow(
          color: Color(0x22584F73),
          offset: Offset(0, 5),
          blurRadius: 0,
        ),
      ],
    ),
    child: Padding(padding: EdgeInsets.all(padding), child: child),
  );
}

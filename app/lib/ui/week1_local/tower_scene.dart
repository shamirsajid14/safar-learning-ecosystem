import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../activity_clay.dart';
import '../safar_theme.dart';

enum TowerStage { ready, setback, rebuilt }

/// Decorative only. The choice controls stay available while the blocks move.
class TowerScene extends StatelessWidget {
  const TowerScene({super.key, required this.stage, this.animate = false});

  final TowerStage stage;
  final bool animate;

  @override
  Widget build(BuildContext context) {
    Widget scene(double progress) => CustomPaint(
      painter: _TowerPainter(stage, progress, clayCalm(context)),
      size: const Size(224, 126),
    );
    return ExcludeSemantics(
      child: Center(
        child: !animate || clayReduceMotion(context)
            ? scene(1)
            : TweenAnimationBuilder<double>(
                tween: Tween(begin: 0, end: 1),
                duration: const Duration(milliseconds: 640),
                builder: (_, progress, _) => scene(progress),
              ),
      ),
    );
  }
}

class _TowerPainter extends CustomPainter {
  const _TowerPainter(this.stage, this.progress, this.calm);

  final TowerStage stage;
  final double progress;
  final bool calm;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    canvas.scale(size.width / 224, size.height / 126);
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        const Rect.fromLTWH(12, 105, 200, 8),
        const Radius.circular(4),
      ),
      Paint()..color = SafarColors.sand,
    );
    const blocks = [
      (70.0, Color(0xFFC47F62)),
      (59.0, Color(0xFF8374B4)),
      (50.0, Color(0xFF518D7B)),
    ];
    final fall = Curves.easeInOut.transform(
      ((progress - .28) / .72).clamp(0.0, 1.0).toDouble(),
    );
    final wobble = stage == TowerStage.setback && progress < .28
        ? math.sin(progress / .28 * math.pi * 2) * .10
        : 0.0;
    for (final (index, (width, tint)) in blocks.indexed) {
      final double stackedY = 94.0 - index * 22;
      var x = 112.0;
      var y = stackedY;
      var angle = wobble * (index + 1);
      if (stage == TowerStage.setback) {
        const offsets = [0.0, -64.0, 58.0];
        const turns = [.05, -.16, .22];
        x += offsets[index] * fall + angle * 12;
        y += (94 - stackedY) * fall;
        angle += turns[index] * fall;
      } else if (index == 2) {
        if (stage == TowerStage.ready) {
          x += 52;
          y -= 22;
        } else {
          y -= 25 * (1 - Curves.easeOut.transform(progress));
        }
      }
      canvas.save();
      canvas.translate(x, y);
      canvas.rotate(angle);
      final area = Rect.fromCenter(
        center: Offset.zero,
        width: width,
        height: 21,
      );
      final block = RRect.fromRectAndRadius(area, const Radius.circular(6));
      canvas.drawRRect(
        block.shift(const Offset(0, 3)),
        Paint()..color = const Color(0x30594B68),
      );
      final color = calm ? const Color(0xFF61736D) : tint;
      canvas.drawRRect(
        block,
        Paint()
          ..shader = LinearGradient(
            colors: [Color.lerp(color, Colors.white, .35)!, color],
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ).createShader(area),
      );
      canvas.restore();
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _TowerPainter oldDelegate) =>
      oldDelegate.stage != stage ||
      oldDelegate.progress != progress ||
      oldDelegate.calm != calm;
}

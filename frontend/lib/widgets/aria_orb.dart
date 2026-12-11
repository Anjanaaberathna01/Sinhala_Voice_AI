import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../core/theme.dart';
import '../models/orb_state.dart';

/// Animated holographic AI orb. Reacts to [state] and, while listening, to the
/// live microphone [level] (0..1).
class AriaOrb extends StatefulWidget {
  const AriaOrb({super.key, required this.size, this.state = OrbState.idle, this.level});

  final double size;
  final OrbState state;
  final ValueListenable<double>? level;

  @override
  State<AriaOrb> createState() => _AriaOrbState();
}

class _AriaOrbState extends State<AriaOrb> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(seconds: 10))..repeat();
  static final ValueNotifier<double> _zero = ValueNotifier<double>(0);

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final level = widget.level ?? _zero;
    return RepaintBoundary(
      child: AnimatedBuilder(
        animation: Listenable.merge([_c, level]),
        builder: (_, __) => CustomPaint(
          size: Size.square(widget.size),
          painter: _OrbPainter(_c.value, widget.state, level.value),
        ),
      ),
    );
  }
}

class _OrbPainter extends CustomPainter {
  _OrbPainter(this.t, this.state, this.level);
  final double t;
  final OrbState state;
  final double level;

  static const _tau = math.pi * 2;

  @override
  void paint(Canvas canvas, Size size) {
    final c = size.center(Offset.zero);
    final base = size.width * .29;

    final pulse = switch (state) {
      OrbState.idle => .03 * math.sin(t * _tau * 2),
      OrbState.listening => .04 + .22 * level,
      OrbState.thinking => .04 * math.sin(t * _tau * 6),
      OrbState.speaking => .07 * math.sin(t * _tau * 5),
    };
    final r = base * (1 + pulse);
    final sphere = Rect.fromCircle(center: c, radius: r);

    // Outer glow.
    final glowRect = Rect.fromCircle(center: c, radius: r * 2.1);
    canvas.drawCircle(
      c,
      r * 2.1,
      Paint()
        ..shader = RadialGradient(colors: [
          AriaColors.violet.fade(.55),
          AriaColors.magenta.fade(.16),
          AriaColors.violet.fade(0),
        ], stops: const [0, .5, 1])
            .createShader(glowRect),
    );

    // Expanding rings (listening / speaking).
    if (state == OrbState.listening || state == OrbState.speaking) {
      final speed = state == OrbState.listening ? 3 : 2;
      for (var i = 0; i < 3; i++) {
        final phase = (t * speed + i / 3) % 1;
        canvas.drawCircle(
          c,
          r * (1.1 + .9 * phase),
          Paint()
            ..style = PaintingStyle.stroke
            ..strokeWidth = 1.6
            ..color = AriaColors.cyan.fade((1 - phase) * .4),
        );
      }
    }

    // Sphere body, clipped.
    canvas.save();
    canvas.clipPath(Path()..addOval(sphere));
    canvas.drawCircle(
      c,
      r,
      Paint()
        ..shader = const RadialGradient(
          center: Alignment(-.35, -.45),
          radius: 1.1,
          colors: [Color(0xFF9BE3FF), AriaColors.violet, Color(0xFF2E0A7A)],
          stops: [0, .5, 1],
        ).createShader(sphere),
    );

    const blobColors = [AriaColors.magenta, AriaColors.blue, AriaColors.purple];
    for (var i = 0; i < 3; i++) {
      final a = t * _tau * (i + 1) + i * 2.1;
      final off = Offset(math.cos(a), math.sin(a * 1.0 + i)) * r * .45;
      canvas.drawCircle(
        c + off,
        r * .55,
        Paint()
          ..color = blobColors[i].fade(.7)
          ..maskFilter = MaskFilter.blur(BlurStyle.normal, r * .3),
      );
    }

    // Glassy highlight.
    canvas.drawOval(
      Rect.fromCenter(center: c + Offset(-r * .32, -r * .58), width: r * .95, height: r * .38),
      Paint()
        ..color = Colors.white.fade(.3)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, r * .1),
    );
    canvas.restore();

    // Rotating holographic rim.
    canvas.drawCircle(
      c,
      r,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.2
        ..shader = SweepGradient(
          colors: [
            AriaColors.cyan.fade(.95),
            AriaColors.magenta.fade(.95),
            AriaColors.cyan.fade(.95),
          ],
          transform: GradientRotation(t * _tau),
        ).createShader(sphere),
    );

    // Thinking arc.
    if (state == OrbState.thinking) {
      canvas.drawArc(
        Rect.fromCircle(center: c, radius: r * 1.28),
        t * _tau * 3,
        math.pi * 1.1,
        false,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 3.2
          ..strokeCap = StrokeCap.round
          ..color = AriaColors.cyan.fade(.9),
      );
    }
  }

  @override
  bool shouldRepaint(covariant _OrbPainter old) => true;
}

import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../core/theme.dart';

/// Stylised 3D-look robot mascot, drawn with gradients (no image asset needed).
/// To use a rendered 3D PNG/Lottie instead, swap this widget's body for
/// `Image.asset('assets/images/aria_robot.png')`.
class AriaRobot extends StatefulWidget {
  const AriaRobot({super.key, required this.size, this.animate = true});
  final double size;
  final bool animate;

  @override
  State<AriaRobot> createState() => _AriaRobotState();
}

class _AriaRobotState extends State<AriaRobot> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(seconds: 4));

  @override
  void initState() {
    super.initState();
    if (widget.animate) _c.repeat();
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.size;
    return RepaintBoundary(
      child: AnimatedBuilder(
        animation: _c,
        builder: (_, __) {
          final bob = math.sin(_c.value * 2 * math.pi) * s * .018;
          return Transform.translate(
            offset: Offset(0, bob),
            child: CustomPaint(size: Size(s, s * 1.1), painter: _RobotPainter(_c.value)),
          );
        },
      ),
    );
  }
}

class _RobotPainter extends CustomPainter {
  _RobotPainter(this.t);
  final double t;

  static const _orangeA = Color(0xFFFFB26B);
  static const _orangeB = Color(0xFFFF6B1A);

  Paint _lin(Rect r, List<Color> colors, {Alignment b = Alignment.topLeft, Alignment e = Alignment.bottomRight}) =>
      Paint()..shader = LinearGradient(begin: b, end: e, colors: colors).createShader(r);

  Paint _rad(Rect r, List<Color> colors, {Alignment center = const Alignment(-.4, -.5)}) =>
      Paint()..shader = RadialGradient(center: center, radius: 1.0, colors: colors).createShader(r);

  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width;
    final cx = s / 2;
    const white = [Color(0xFFFFFFFF), Color(0xFFE6E0F7), Color(0xFFB4A9D8)];

    // Floor glow.
    canvas.drawOval(
      Rect.fromCenter(center: Offset(cx, s * 1.05), width: s * .6, height: s * .08),
      Paint()
        ..color = AriaColors.violet.fade(.7)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, s * .03),
    );

    // Legs.
    for (final dx in [-.115, .035]) {
      final r = RRect.fromRectAndRadius(
        Rect.fromLTWH(cx + dx * s, s * .86, s * .08, s * .13),
        Radius.circular(s * .035),
      );
      canvas.drawRRect(r, _lin(r.outerRect, [_orangeA, _orangeB]));
    }

    // Arms.
    for (final side in [-1.0, 1.0]) {
      canvas.save();
      canvas.translate(cx + side * s * .2, s * .64);
      canvas.rotate(side * -.35);
      final r = RRect.fromRectAndRadius(
        Rect.fromLTWH(-s * .035, 0, s * .07, s * .2),
        Radius.circular(s * .035),
      );
      canvas.drawRRect(r, _lin(r.outerRect, white));
      canvas.drawCircle(Offset(0, s * .21), s * .042, _lin(Rect.fromCircle(center: Offset(0, s * .21), radius: s * .042), [_orangeA, _orangeB]));
      canvas.restore();
    }

    // Body.
    final body = RRect.fromRectAndRadius(
      Rect.fromCenter(center: Offset(cx, s * .73), width: s * .36, height: s * .32),
      Radius.circular(s * .15),
    );
    canvas.drawRRect(body, _rad(body.outerRect, white));
    final band = RRect.fromRectAndRadius(
      Rect.fromCenter(center: Offset(cx, s * .83), width: s * .3, height: s * .045),
      Radius.circular(s * .02),
    );
    canvas.drawRRect(band, _lin(band.outerRect, [_orangeA, _orangeB]));
    canvas.drawCircle(
      Offset(cx, s * .72),
      s * .05,
      Paint()
        ..color = AriaColors.cyan.fade(.8)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, s * .02),
    );
    canvas.drawCircle(Offset(cx, s * .72), s * .026, Paint()..color = AriaColors.cyan);

    // Ear pods.
    for (final side in [-1.0, 1.0]) {
      final c = Offset(cx + side * s * .285, s * .39);
      canvas.drawCircle(c, s * .065, _lin(Rect.fromCircle(center: c, radius: s * .065), [_orangeA, _orangeB]));
      canvas.drawCircle(c, s * .03, Paint()..color = AriaColors.cyan.fade(.9));
    }

    // Antenna.
    canvas.drawLine(Offset(cx, s * .12), Offset(cx, s * .065),
        Paint()..color = const Color(0xFFB4A9D8)..strokeWidth = s * .01..strokeCap = StrokeCap.round);
    canvas.drawCircle(
      Offset(cx, s * .055),
      s * .03,
      Paint()
        ..color = AriaColors.magenta.fade(.9)
        ..maskFilter = MaskFilter.blur(BlurStyle.normal, s * .015),
    );
    canvas.drawCircle(Offset(cx, s * .055), s * .016, Paint()..color = Colors.white);

    // Helmet.
    final head = Rect.fromCircle(center: Offset(cx, s * .39), radius: s * .27);
    canvas.drawCircle(head.center, head.width / 2, _rad(head, white));
    canvas.drawCircle(
      head.center,
      head.width / 2,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * .008
        ..color = Colors.white.fade(.6),
    );

    // Visor.
    final visor = RRect.fromRectAndRadius(
      Rect.fromCenter(center: Offset(cx, s * .395), width: s * .42, height: s * .27),
      Radius.circular(s * .13),
    );
    canvas.drawRRect(
      visor,
      _lin(visor.outerRect, const [Color(0xFF2A1670), Color(0xFF07020F)],
          b: Alignment.topCenter, e: Alignment.bottomCenter),
    );
    canvas.drawRRect(
      visor,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * .006
        ..color = AriaColors.violet.fade(.7),
    );

    // Eyes (blink near the end of each loop).
    final blink = (t > .93 && t < .97) ? .12 : 1.0;
    for (final dx in [-.085, .085]) {
      final eye = Rect.fromCenter(
        center: Offset(cx + dx * s, s * .385),
        width: s * .075,
        height: s * .095 * blink,
      );
      canvas.drawOval(
        eye.inflate(s * .012),
        Paint()
          ..color = AriaColors.cyan.fade(.75)
          ..maskFilter = MaskFilter.blur(BlurStyle.normal, s * .018),
      );
      canvas.drawOval(eye, Paint()..color = const Color(0xFF9CF4FF));
    }
    // Smile.
    canvas.drawArc(
      Rect.fromCenter(center: Offset(cx, s * .43), width: s * .07, height: s * .04),
      .2,
      math.pi - .4,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * .008
        ..strokeCap = StrokeCap.round
        ..color = AriaColors.cyan.fade(.9),
    );
    // Visor highlight.
    canvas.drawArc(
      visor.outerRect.deflate(s * .02),
      math.pi * 1.05,
      math.pi * .35,
      false,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = s * .012
        ..strokeCap = StrokeCap.round
        ..color = Colors.white.fade(.22),
    );
  }

  @override
  bool shouldRepaint(covariant _RobotPainter old) => old.t != t;
}

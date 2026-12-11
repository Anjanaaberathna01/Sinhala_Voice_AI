import 'package:flutter/material.dart';

import '../core/theme.dart';

/// Deep purple gradient with soft glowing blobs.
class AriaBackground extends StatelessWidget {
  const AriaBackground({super.key, required this.child});
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Stack(
      clipBehavior: Clip.hardEdge,
      children: [
        const Positioned.fill(
          child: DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [AriaColors.bg2, AriaColors.bg1, AriaColors.bg0],
                stops: [0, .45, 1],
              ),
            ),
          ),
        ),
        Positioned(top: -140, right: -110, child: _Glow(AriaColors.violet.fade(.5), 380)),
        Positioned(bottom: -170, left: -130, child: _Glow(AriaColors.blue.fade(.25), 400)),
        Positioned(top: 260, left: -160, child: _Glow(AriaColors.magenta.fade(.18), 300)),
        child,
      ],
    );
  }
}

class _Glow extends StatelessWidget {
  const _Glow(this.color, this.size);
  final Color color;
  final double size;

  @override
  Widget build(BuildContext context) {
    return IgnorePointer(
      child: Container(
        width: size,
        height: size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: RadialGradient(colors: [color, color.withAlpha(0)]),
        ),
      ),
    );
  }
}

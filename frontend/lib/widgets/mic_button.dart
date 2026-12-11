import 'package:flutter/material.dart';

import '../core/theme.dart';
import '../models/orb_state.dart';

class MicButton extends StatelessWidget {
  const MicButton({super.key, required this.state, required this.onTap, this.size = 76});

  final OrbState state;
  final VoidCallback onTap;
  final double size;

  @override
  Widget build(BuildContext context) {
    final listening = state == OrbState.listening;
    final thinking = state == OrbState.thinking;
    final glow = listening ? AriaColors.danger : AriaColors.violet;

    return GestureDetector(
      onTap: thinking ? null : onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 250),
        width: size,
        height: size,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          gradient: listening
              ? const LinearGradient(colors: [AriaColors.danger, AriaColors.magenta])
              : AriaColors.accent,
          boxShadow: [BoxShadow(color: glow.fade(.6), blurRadius: 28, spreadRadius: 2)],
        ),
        child: Center(
          child: thinking
              ? SizedBox(
                  width: size * .36,
                  height: size * .36,
                  child: const CircularProgressIndicator(strokeWidth: 2.5, color: Colors.white),
                )
              : Icon(listening ? Icons.stop_rounded : Icons.mic_rounded,
                  size: size * .46, color: Colors.white),
        ),
      ),
    );
  }
}

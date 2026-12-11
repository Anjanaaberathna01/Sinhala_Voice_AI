import 'package:flutter/material.dart';

extension ColorFade on Color {
  /// Returns this colour with an absolute opacity (0..1).
  Color fade(double opacity) =>
      withAlpha((opacity.clamp(0.0, 1.0) * 255).round());
}

class AriaColors {
  AriaColors._();

  static const bg0 = Color(0xFF07020F);
  static const bg1 = Color(0xFF160836);
  static const bg2 = Color(0xFF2A0F63);
  static const violet = Color(0xFF8B5CF6);
  static const purple = Color(0xFFA855F7);
  static const magenta = Color(0xFFD946EF);
  static const blue = Color(0xFF38BDF8);
  static const cyan = Color(0xFF22D3EE);
  static const orange = Color(0xFFFF8A3D);
  static const textDim = Color(0xFFB9ABDD);
  static const danger = Color(0xFFFF5C7A);
  static const success = Color(0xFF34D399);

  static const LinearGradient accent = LinearGradient(
    colors: [violet, magenta],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient cool = LinearGradient(
    colors: [blue, violet],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );
}

ThemeData buildAriaTheme() {
  final base = ThemeData.dark(useMaterial3: true);
  return base.copyWith(
    scaffoldBackgroundColor: Colors.transparent,
    colorScheme: ColorScheme.fromSeed(
      seedColor: AriaColors.violet,
      brightness: Brightness.dark,
    ).copyWith(surface: AriaColors.bg1),
    textTheme: base.textTheme.apply(
      bodyColor: Colors.white,
      displayColor: Colors.white,
    ),
    dialogTheme: DialogThemeData(
      backgroundColor: AriaColors.bg1,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: AriaColors.bg2,
      contentTextStyle: const TextStyle(color: Colors.white),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
    ),
    switchTheme: SwitchThemeData(
      thumbColor: WidgetStateProperty.resolveWith(
        (s) => s.contains(WidgetState.selected) ? Colors.white : AriaColors.textDim,
      ),
      trackColor: WidgetStateProperty.resolveWith(
        (s) => s.contains(WidgetState.selected)
            ? AriaColors.violet
            : Colors.white.fade(.12),
      ),
      trackOutlineColor: WidgetStateProperty.all(Colors.transparent),
    ),
  );
}

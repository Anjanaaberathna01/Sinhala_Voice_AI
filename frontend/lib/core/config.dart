/// App-wide configuration.
///
/// The backend URL is user-editable inside the app (Settings -> Server) and is
/// persisted. This value is only the first-run default. Override it at build
/// time without editing code:
///   flutter run --dart-define=ARIA_BASE_URL=http://192.168.1.50:8000
class AppConfig {
  AppConfig._();

  /// 10.0.2.2 is the host PC as seen from the Android emulator.
  static const String defaultBaseUrl = String.fromEnvironment(
    'ARIA_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000',
  );

  /// /chat runs LLM + TTS; a CPU-only local LLM can take a while.
  static const Duration chatTimeout = Duration(seconds: 180);
  static const Duration shortTimeout = Duration(seconds: 15);
}

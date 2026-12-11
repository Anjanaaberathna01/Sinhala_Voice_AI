import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../core/config.dart';

/// Persisted user settings: server URL, selected voice, private mode, etc.
class SettingsProvider extends ChangeNotifier {
  static const _kUrl = 'base_url';
  static const _kVoice = 'voice';
  static const _kPrivate = 'private_mode';
  static const _kAuto = 'auto_play';
  static const _kOnboarded = 'onboarded';

  SharedPreferences? _prefs;

  String baseUrl = AppConfig.defaultBaseUrl;
  String voice = 'female';
  bool privateMode = false;
  bool autoPlay = true;
  bool onboarded = false;

  Future<void> load() async {
    final p = _prefs = await SharedPreferences.getInstance();
    baseUrl = p.getString(_kUrl) ?? baseUrl;
    voice = p.getString(_kVoice) ?? voice;
    privateMode = p.getBool(_kPrivate) ?? privateMode;
    autoPlay = p.getBool(_kAuto) ?? autoPlay;
    onboarded = p.getBool(_kOnboarded) ?? onboarded;
  }

  static String normalizeUrl(String input) {
    var s = input.trim();
    if (s.isEmpty) return AppConfig.defaultBaseUrl;
    if (!RegExp(r'^https?://', caseSensitive: false).hasMatch(s)) s = 'http://$s';
    while (s.endsWith('/')) {
      s = s.substring(0, s.length - 1);
    }
    return s;
  }

  Future<void> setBaseUrl(String v) async {
    baseUrl = normalizeUrl(v);
    await _prefs?.setString(_kUrl, baseUrl);
    notifyListeners();
  }

  Future<void> setVoice(String v) async {
    voice = v;
    await _prefs?.setString(_kVoice, v);
    notifyListeners();
  }

  Future<void> setPrivateMode(bool v) async {
    privateMode = v;
    await _prefs?.setBool(_kPrivate, v);
    notifyListeners();
  }

  Future<void> setAutoPlay(bool v) async {
    autoPlay = v;
    await _prefs?.setBool(_kAuto, v);
    notifyListeners();
  }

  Future<void> completeOnboarding() async {
    onboarded = true;
    await _prefs?.setBool(_kOnboarded, true);
    notifyListeners();
  }
}

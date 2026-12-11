import 'dart:async';
import 'dart:convert';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/foundation.dart';

import '../models/chat_message.dart';
import '../models/file_item.dart';
import '../models/orb_state.dart';
import '../services/api_client.dart';
import '../services/audio_service.dart';
import 'settings_provider.dart';

/// Owns the conversation, microphone recording, the /chat round-trip and
/// playback of the returned voice audio. Every reply comes from the backend.
class ChatProvider extends ChangeNotifier {
  ChatProvider(this.settings) {
    _stateSub = _audio.onPlayerState.listen((s) {
      if ((s == PlayerState.completed || s == PlayerState.stopped) &&
          orb == OrbState.speaking) {
        _setOrb(OrbState.idle);
      }
    });
  }

  final SettingsProvider settings;
  final AudioService _audio = AudioService();
  StreamSubscription<PlayerState>? _stateSub;
  StreamSubscription? _ampSub;

  final List<ChatMessage> messages = [];
  final ValueNotifier<double> level = ValueNotifier<double>(0);

  OrbState orb = OrbState.idle;

  /// Last failure, shown on the home screen. Cleared on the next action.
  String? lastError;

  ApiClient get _api => ApiClient(settings.baseUrl);

  ChatMessage? get lastReply {
    for (var i = messages.length - 1; i >= 0; i--) {
      final m = messages[i];
      if (m.sender == Sender.aria && !m.isError) return m;
    }
    return null;
  }

  void _setOrb(OrbState s) {
    if (orb == s) return;
    orb = s;
    notifyListeners();
  }

  void _add(ChatMessage m) {
    messages.add(m);
    notifyListeners();
  }

  void _fail(String message, {String? retryText}) {
    lastError = message;
    _add(ChatMessage(
      sender: Sender.aria,
      text: message,
      isError: true,
      retryText: retryText,
    ));
    _setOrb(OrbState.idle);
  }

  // ------------------------------------------------------------ text chat

  Future<void> sendText(String text) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty || orb == OrbState.thinking || orb == OrbState.listening) {
      return;
    }
    await _audio.stopPlayback();
    _setOrb(OrbState.thinking);
    await _send(trimmed);
  }

  /// Caller must already have set the orb to [OrbState.thinking].
  Future<void> _send(String text) async {
    lastError = null;
    _add(ChatMessage(sender: Sender.user, text: text, isPrivate: settings.privateMode));

    try {
      final res = await _api.chat(
        message: text,
        voice: settings.voice,
        private: settings.privateMode,
      );

      String? audioPath;
      if (res.audioBase64.isNotEmpty) {
        try {
          audioPath = await _audio.saveWav(base64Decode(res.audioBase64));
        } catch (_) {
          audioPath = null; // text still shown even if audio decode fails
        }
      }

      final files = res.fileData == null ? <FileItem>[] : FileItem.parse(res.fileData);

      _add(ChatMessage(
        sender: Sender.aria,
        text: res.aiResponse,
        audioPath: audioPath,
        files: files,
        isPrivate: res.isPrivate,
      ));

      if (audioPath != null && settings.autoPlay) {
        _setOrb(OrbState.speaking);
        try {
          await _audio.playFile(audioPath);
        } catch (_) {
          _setOrb(OrbState.idle);
        }
      } else {
        _setOrb(OrbState.idle);
      }
    } on ApiException catch (e) {
      _fail(e.message, retryText: text);
    } catch (e) {
      _fail('Something went wrong: $e', retryText: text);
    }
  }

  Future<void> retry(ChatMessage errorMessage) async {
    final text = errorMessage.retryText;
    if (text == null) return;
    messages.remove(errorMessage);
    // The failed attempt's user bubble is still in the list; drop it so the
    // retry does not show the same message twice.
    for (var i = messages.length - 1; i >= 0; i--) {
      if (messages[i].sender == Sender.user && messages[i].text == text) {
        messages.removeAt(i);
        break;
      }
    }
    notifyListeners();
    await sendText(text);
  }

  // ----------------------------------------------------------- voice input

  Future<void> toggleMic() async {
    if (orb == OrbState.thinking) return;
    if (orb == OrbState.listening) {
      await _finishRecording();
      return;
    }

    await _audio.stopPlayback();
    lastError = null;
    try {
      final ok = await _audio.startRecording();
      if (!ok) {
        _fail('Microphone permission is required to talk to ARIA. Enable it in Android settings.');
        return;
      }
    } catch (e) {
      _fail('Could not start recording: $e');
      return;
    }

    _ampSub = _audio.amplitude().listen((a) {
      // current is in dBFS (-160..0); map roughly -45..0 to 0..1
      level.value = ((a.current + 45) / 45).clamp(0.0, 1.0);
    });
    _setOrb(OrbState.listening);
  }

  Future<void> cancelRecording() async {
    if (orb != OrbState.listening) return;
    await _ampSub?.cancel();
    level.value = 0;
    await _audio.cancelRecording();
    _setOrb(OrbState.idle);
  }

  Future<void> _finishRecording() async {
    await _ampSub?.cancel();
    level.value = 0;
    _setOrb(OrbState.thinking);

    String? path;
    try {
      path = await _audio.stopRecording();
      if (path == null) {
        _fail('No audio was recorded. Please try again.');
        return;
      }
      final text = (await _api.transcribe(path)).trim();
      if (text.isEmpty) {
        _fail("I couldn't hear anything. Please speak a little closer to the microphone.");
        return;
      }
      await _send(text);
    } on ApiException catch (e) {
      _fail(e.message);
    } catch (e) {
      _fail('Voice input failed: $e');
    } finally {
      if (path != null) await _audio.deleteQuietly(path);
    }
  }

  // -------------------------------------------------------------- playback

  Future<void> replay(ChatMessage m) async {
    final p = m.audioPath;
    if (p == null) return;
    _setOrb(OrbState.speaking);
    try {
      await _audio.playFile(p);
    } catch (_) {
      _setOrb(OrbState.idle);
    }
  }

  Future<void> stopSpeaking() async {
    await _audio.stopPlayback();
    _setOrb(OrbState.idle);
  }

  /// Plays WAV bytes returned by /speak (voice preview).
  Future<void> playBytes(Uint8List wav) async {
    final path = await _audio.saveWav(wav);
    _setOrb(OrbState.speaking);
    await _audio.playFile(path);
  }

  void clearLocal() {
    messages.clear();
    lastError = null;
    notifyListeners();
  }

  @override
  void dispose() {
    _stateSub?.cancel();
    _ampSub?.cancel();
    level.dispose();
    _audio.dispose();
    super.dispose();
  }
}

import 'dart:io';
import 'dart:typed_data';

import 'package:audioplayers/audioplayers.dart';
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

/// Recording (for /transcribe) and playback (for ARIA's WAV replies).
class AudioService {
  final AudioPlayer _player = AudioPlayer();
  final AudioRecorder _recorder = AudioRecorder();

  Stream<void> get onComplete => _player.onPlayerComplete;
  Stream<PlayerState> get onPlayerState => _player.onPlayerStateChanged;

  Future<String> saveWav(Uint8List bytes) async {
    final dir = await getTemporaryDirectory();
    final file = File('${dir.path}/aria_${DateTime.now().microsecondsSinceEpoch}.wav');
    await file.writeAsBytes(bytes, flush: true);
    return file.path;
  }

  Future<void> playFile(String path) async {
    await _player.stop();
    await _player.play(DeviceFileSource(path));
  }

  Future<void> stopPlayback() => _player.stop();

  /// Returns false when the microphone permission is denied.
  Future<bool> startRecording() async {
    if (!await _recorder.hasPermission()) return false;
    final dir = await getTemporaryDirectory();
    final path = '${dir.path}/rec_${DateTime.now().microsecondsSinceEpoch}.wav';
    await _recorder.start(
      const RecordConfig(encoder: AudioEncoder.wav, sampleRate: 16000, numChannels: 1),
      path: path,
    );
    return true;
  }

  Stream<Amplitude> amplitude() =>
      _recorder.onAmplitudeChanged(const Duration(milliseconds: 100));

  Future<String?> stopRecording() => _recorder.stop();

  Future<void> cancelRecording() async {
    final path = await _recorder.stop();
    if (path != null) await deleteQuietly(path);
  }

  Future<void> deleteQuietly(String path) async {
    try {
      final f = File(path);
      if (await f.exists()) await f.delete();
    } catch (_) {}
  }

  Future<void> dispose() async {
    await _player.dispose();
    await _recorder.dispose();
  }
}

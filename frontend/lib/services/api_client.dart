import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../core/config.dart';
import '../models/chat_response.dart';
import '../models/history_item.dart';
import '../models/voice_option.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});
  final String message;
  final int? statusCode;
  @override
  String toString() => message;
}

/// Thin client for the existing ARIA FastAPI backend.
///
/// Endpoints used (all taken from backend/main.py):
///   GET  /health            GET  /voices
///   POST /chat              POST /transcribe (multipart "file")
///   POST /speak             GET/DELETE /history
///   GET  /files/authorized  POST /files/browse | /files/search | /files/open
///
/// FastAPI errors arrive as {"detail": "..."} and are surfaced as
/// [ApiException]s with a readable message.
class ApiClient {
  ApiClient(String baseUrl)
      : baseUrl = baseUrl.trim().replaceAll(RegExp(r'/+$'), '');

  final String baseUrl;

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('$baseUrl$path').replace(queryParameters: query);

  static const _json = {'Content-Type': 'application/json'};

  Future<T> _guard<T>(Future<T> Function() call, Duration timeout) async {
    try {
      return await call().timeout(timeout);
    } on TimeoutException {
      throw ApiException(
        'The server took too long to respond. If a local LLM is loading, wait a moment and try again.',
      );
    } on SocketException {
      throw ApiException(
        'Cannot reach the ARIA server at $baseUrl. Check Wi-Fi, the IP address, and that the backend is running with --host 0.0.0.0.',
      );
    } on http.ClientException catch (e) {
      throw ApiException('Connection problem: ${e.message}');
    } on HandshakeException {
      throw ApiException('Secure connection failed. Use http:// for a local server.');
    } on FormatException {
      throw ApiException('The server address looks invalid: $baseUrl');
    } on ArgumentError {
      throw ApiException('The server address looks invalid: $baseUrl');
    }
  }

  dynamic _tryJson(http.Response res) {
    if (res.bodyBytes.isEmpty) return null;
    try {
      return jsonDecode(utf8.decode(res.bodyBytes));
    } catch (_) {
      return null;
    }
  }

  String _detail(dynamic body, int code) {
    if (body is Map) {
      final d = body['detail'];
      if (d is String && d.isNotEmpty) return d;
      if (d is List && d.isNotEmpty) {
        return d.map((e) => e is Map ? (e['msg'] ?? e).toString() : e.toString()).join('\n');
      }
      final m = body['message'];
      if (m is String && m.isNotEmpty) return m;
    }
    switch (code) {
      case 400:
        return 'The server rejected the request.';
      case 404:
        return 'Not found on the server.';
      case 422:
        return 'The request was not in the format the server expects.';
      case 500:
        return 'The ARIA server hit an internal error.';
      case 502:
      case 503:
      case 504:
        return 'The ARIA server is unavailable.';
      default:
        return 'Request failed (HTTP $code).';
    }
  }

  Map<String, dynamic> _decode(http.Response res) {
    final body = _tryJson(res);
    if (res.statusCode >= 200 && res.statusCode < 300) {
      if (body is Map<String, dynamic>) return body;
      throw ApiException('Unexpected response from the server.', statusCode: res.statusCode);
    }
    throw ApiException(_detail(body, res.statusCode), statusCode: res.statusCode);
  }

  /// Some endpoints report failure as HTTP 200 + {"status": "error"}.
  Map<String, dynamic> _checked(Map<String, dynamic> m) {
    if (m['status'] == 'error') {
      throw ApiException((m['message'] ?? 'The server reported an error.').toString());
    }
    return m;
  }

  // ---------------------------------------------------------------- basics

  Future<bool> health() async {
    final res = await _guard(() => http.get(_uri('/health')), AppConfig.shortTimeout);
    return _decode(res)['status'] == 'healthy';
  }

  Future<List<VoiceOption>> voices() async {
    final res = await _guard(() => http.get(_uri('/voices')), AppConfig.shortTimeout);
    final list = _decode(res)['voices'];
    if (list is! List) return VoiceOption.fallback;
    final parsed = list
        .whereType<Map>()
        .map((e) => VoiceOption.fromJson(Map<String, dynamic>.from(e)))
        .where((v) => v.id.isNotEmpty)
        .toList();
    return parsed.isEmpty ? VoiceOption.fallback : parsed;
  }

  // ------------------------------------------------------------------ chat

  Future<ChatResponse> chat({
    required String message,
    required String voice,
    required bool private,
  }) async {
    final res = await _guard(
      () => http.post(
        _uri('/chat'),
        headers: _json,
        body: jsonEncode({'message': message, 'voice': voice, 'private': private}),
      ),
      AppConfig.chatTimeout,
    );
    return ChatResponse.fromJson(_decode(res));
  }

  /// Speech-to-text. Returns the transcription string.
  Future<String> transcribe(String audioFilePath) async {
    final res = await _guard(() async {
      final req = http.MultipartRequest('POST', _uri('/transcribe'));
      req.files.add(await http.MultipartFile.fromPath(
        'file',
        audioFilePath,
        filename: 'recording.wav',
      ));
      final streamed = await req.send();
      return http.Response.fromStream(streamed);
    }, AppConfig.chatTimeout);
    return (_decode(res)['transcription'] ?? '').toString();
  }

  /// Text-to-speech preview. Returns WAV bytes.
  Future<Uint8List> speak(String text, String voice) async {
    final res = await _guard(
      () => http.post(
        _uri('/speak'),
        headers: _json,
        body: jsonEncode({'text': text, 'voice': voice}),
      ),
      AppConfig.chatTimeout,
    );
    if (res.statusCode != 200) {
      throw ApiException(_detail(_tryJson(res), res.statusCode), statusCode: res.statusCode);
    }
    return res.bodyBytes;
  }

  // --------------------------------------------------------------- history

  Future<List<HistoryItem>> history({int limit = 50}) async {
    final res = await _guard(
      () => http.get(_uri('/history', {'limit': '$limit'})),
      AppConfig.shortTimeout,
    );
    final list = _decode(res)['conversations'];
    if (list is! List) return const [];
    return list.map(HistoryItem.fromJson).toList();
  }

  Future<String> clearHistory() async {
    final res = await _guard(() => http.delete(_uri('/history')), AppConfig.shortTimeout);
    return (_decode(res)['message'] ?? 'History cleared.').toString();
  }

  // ----------------------------------------------------------------- files

  Future<Map<String, dynamic>> authorizedFiles() async {
    final res = await _guard(() => http.get(_uri('/files/authorized')), AppConfig.shortTimeout);
    return _checked(_decode(res));
  }

  Future<Map<String, dynamic>> browse(String folderPath) async {
    final res = await _guard(
      () => http.post(_uri('/files/browse'), headers: _json, body: jsonEncode({'folder_path': folderPath})),
      AppConfig.shortTimeout,
    );
    return _checked(_decode(res));
  }

  Future<Map<String, dynamic>> searchFiles(String query) async {
    final res = await _guard(
      () => http.post(_uri('/files/search'), headers: _json, body: jsonEncode({'query': query})),
      AppConfig.shortTimeout,
    );
    return _checked(_decode(res));
  }

  /// Opens the item on the machine that runs the backend (not on the phone).
  Future<String> openItem(String path, String itemType) async {
    final res = await _guard(
      () => http.post(_uri('/files/open'), headers: _json, body: jsonEncode({'path': path, 'item_type': itemType})),
      AppConfig.shortTimeout,
    );
    final m = _checked(_decode(res));
    return (m['message'] ?? 'Opened on the computer.').toString();
  }
}

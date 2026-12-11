import 'package:aria_assistant/models/chat_response.dart';
import 'package:aria_assistant/models/file_item.dart';
import 'package:aria_assistant/providers/settings_provider.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('ChatResponse parses the /chat contract', () {
    final r = ChatResponse.fromJson({
      'status': 'success',
      'user_message': 'hi',
      'ai_response': 'hello',
      'file_data': null,
      'voice': 'female',
      'audio_format': 'wav',
      'audio_base64': 'AAAA',
      'private': true,
      'performance': {'total_seconds': 1.2},
    });
    expect(r.aiResponse, 'hello');
    expect(r.audioFormat, 'wav');
    expect(r.isPrivate, isTrue);
    expect(r.fileData, isNull);
  });

  test('FileItem.parse collects nested files and folders', () {
    final items = FileItem.parse({
      'status': 'success',
      'folders': [
        {
          'path': r'C:\Docs',
          'items': [
            {'name': 'a.pdf', 'path': r'C:\Docs\a.pdf', 'type': 'file'},
            {'name': 'Sub', 'path': r'C:\Docs\Sub', 'type': 'folder'},
          ],
        }
      ],
    });
    expect(items.where((i) => i.isFolder).length, 2);
    expect(items.firstWhere((i) => i.name == 'a.pdf').parent, r'C:\Docs');
  });

  test('normalizeUrl adds scheme and trims slashes', () {
    expect(SettingsProvider.normalizeUrl('192.168.1.5:8000/'), 'http://192.168.1.5:8000');
  });
}

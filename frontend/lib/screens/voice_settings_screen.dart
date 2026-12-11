import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/voice_option.dart';
import '../providers/chat_provider.dart';
import '../providers/settings_provider.dart';
import '../services/api_client.dart';
import '../widgets/glass_card.dart';
import '../widgets/state_views.dart';

class VoiceSettingsScreen extends StatefulWidget {
  const VoiceSettingsScreen({super.key});

  @override
  State<VoiceSettingsScreen> createState() => _VoiceSettingsScreenState();
}

class _VoiceSettingsScreenState extends State<VoiceSettingsScreen> {
  static const _sample = 'ආයුබෝවන්! මම ARIA, ඔබේ සිංහල හඬ සහායකයා.';

  List<VoiceOption> _voices = VoiceOption.fallback;
  bool _loading = true;
  String? _error;
  String? _previewing;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final url = context.read<SettingsProvider>().baseUrl;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final v = await ApiClient(url).voices();
      if (!mounted) return;
      setState(() => _voices = v);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _preview(VoiceOption v) async {
    final chat = context.read<ChatProvider>();
    final url = context.read<SettingsProvider>().baseUrl;
    final messenger = ScaffoldMessenger.of(context);
    setState(() => _previewing = v.id);
    try {
      final bytes = await ApiClient(url).speak(_sample, v.id);
      await chat.playBytes(bytes);
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    } catch (e) {
      messenger.showSnackBar(SnackBar(content: Text('Could not play preview: $e')));
    } finally {
      if (mounted) setState(() => _previewing = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final settings = context.watch<SettingsProvider>();

    return SafeArea(
      bottom: false,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 14, 20, 24),
        children: [
          const Text('Voice', style: TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          const Text('Choose the Sinhala voice ARIA speaks with.',
              style: TextStyle(color: AriaColors.textDim)),
          const SizedBox(height: 18),
          if (_error != null) ...[
            ErrorBanner(message: '$_error\nShowing default voices.', onRetry: _load),
            const SizedBox(height: 14),
          ],
          if (_loading) const LinearProgressIndicator(minHeight: 2),
          for (final v in _voices)
            Padding(
              padding: const EdgeInsets.only(bottom: 14),
              child: GlassCard(
                selected: settings.voice == v.id,
                onTap: () => settings.setVoice(v.id),
                padding: const EdgeInsets.all(16),
                child: Row(
                  children: [
                    Container(
                      width: 56,
                      height: 56,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        gradient: v.gender == 'male' ? AriaColors.cool : AriaColors.accent,
                      ),
                      child: Icon(
                        v.gender == 'male' ? Icons.man_rounded : Icons.woman_rounded,
                        size: 32,
                      ),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(v.gender.isEmpty ? 'Voice' : '${v.gender[0].toUpperCase()}${v.gender.substring(1)} voice',
                              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
                          const SizedBox(height: 2),
                          Text(v.voiceName,
                              style: const TextStyle(color: AriaColors.textDim, fontSize: 13)),
                        ],
                      ),
                    ),
                    _previewing == v.id
                        ? const SizedBox(
                            width: 24,
                            height: 24,
                            child: CircularProgressIndicator(strokeWidth: 2.4))
                        : IconButton(
                            tooltip: 'Preview',
                            onPressed: _previewing == null ? () => _preview(v) : null,
                            icon: const Icon(Icons.play_circle_fill_rounded, size: 32, color: AriaColors.cyan),
                          ),
                    Icon(
                      settings.voice == v.id
                          ? Icons.radio_button_checked_rounded
                          : Icons.radio_button_off_rounded,
                      color: settings.voice == v.id ? AriaColors.violet : AriaColors.textDim,
                    ),
                  ],
                ),
              ),
            ),
          GlassCard(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            child: SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text('Speak replies automatically'),
              subtitle: const Text('Play ARIA\'s voice as soon as a reply arrives.',
                  style: TextStyle(color: AriaColors.textDim)),
              value: settings.autoPlay,
              onChanged: settings.setAutoPlay,
            ),
          ),
        ],
      ),
    );
  }
}

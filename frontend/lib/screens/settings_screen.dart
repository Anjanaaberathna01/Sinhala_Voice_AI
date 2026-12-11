import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/history_item.dart';
import '../providers/settings_provider.dart';
import '../services/api_client.dart';
import '../widgets/glass_card.dart';
import '../widgets/state_views.dart';

/// "More": private mode, server address and saved conversation history.
class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late final TextEditingController _url;
  late Future<List<HistoryItem>> _history;
  bool _testing = false;
  String? _testMessage;
  bool _testOk = false;

  @override
  void initState() {
    super.initState();
    final s = context.read<SettingsProvider>();
    _url = TextEditingController(text: s.baseUrl);
    _history = ApiClient(s.baseUrl).history(limit: 50);
  }

  @override
  void dispose() {
    _url.dispose();
    super.dispose();
  }

  void _refreshHistory() {
    final base = context.read<SettingsProvider>().baseUrl;
    setState(() => _history = ApiClient(base).history(limit: 50));
  }

  Future<void> _test() async {
    setState(() {
      _testing = true;
      _testMessage = null;
    });
    try {
      final ok = await ApiClient(SettingsProvider.normalizeUrl(_url.text)).health();
      if (!mounted) return;
      setState(() {
        _testOk = ok;
        _testMessage = ok ? 'Connected to ARIA backend' : 'Server answered but is not healthy';
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _testOk = false;
        _testMessage = e.message;
      });
    } finally {
      if (mounted) setState(() => _testing = false);
    }
  }

  Future<void> _save() async {
    final settings = context.read<SettingsProvider>();
    final messenger = ScaffoldMessenger.of(context);
    await settings.setBaseUrl(_url.text);
    _url.text = settings.baseUrl;
    messenger.showSnackBar(SnackBar(content: Text('Server set to ${settings.baseUrl}')));
    _refreshHistory();
  }

  Future<void> _clearHistory() async {
    final settings = context.read<SettingsProvider>();
    final messenger = ScaffoldMessenger.of(context);
    final sure = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Clear conversation history?'),
        content: const Text('This asks the ARIA backend to clear its conversation history. It cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Clear', style: TextStyle(color: AriaColors.danger)),
          ),
        ],
      ),
    );
    if (sure != true) return;
    try {
      final msg = await ApiClient(settings.baseUrl).clearHistory();
      messenger.showSnackBar(SnackBar(content: Text(msg)));
      _refreshHistory();
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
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
          const Text('History & Privacy',
              style: TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
          const SectionLabel('Private mode'),
          GlassCard(
            selected: settings.privateMode,
            tint: settings.privateMode ? AriaColors.magenta : null,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
            child: SwitchListTile(
              contentPadding: EdgeInsets.zero,
              secondary: Icon(Icons.lock_rounded,
                  color: settings.privateMode ? AriaColors.magenta : AriaColors.textDim),
              title: const Text('Private conversations'),
              subtitle: const Text(
                'Sends private=true to the backend. The backend then does not save the conversation, '
                'skips task/memory commands and agent tools, and replies using plain chat only.',
                style: TextStyle(color: AriaColors.textDim, height: 1.35, fontSize: 12.5),
              ),
              value: settings.privateMode,
              onChanged: settings.setPrivateMode,
            ),
          ),
          const SectionLabel('Server'),
          GlassCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                TextField(
                  controller: _url,
                  keyboardType: TextInputType.url,
                  autocorrect: false,
                  decoration: const InputDecoration(
                    labelText: 'Backend base URL',
                    hintText: 'http://192.168.1.50:8000',
                    prefixIcon: Icon(Icons.dns_rounded),
                  ),
                ),
                const SizedBox(height: 6),
                const Text('Emulator: http://10.0.2.2:8000 · Phone: your PC\'s Wi-Fi IP',
                    style: TextStyle(fontSize: 12, color: AriaColors.textDim)),
                if (_testMessage != null) ...[
                  const SizedBox(height: 10),
                  Row(children: [
                    Icon(_testOk ? Icons.check_circle_rounded : Icons.error_rounded,
                        size: 18, color: _testOk ? AriaColors.success : AriaColors.danger),
                    const SizedBox(width: 8),
                    Expanded(child: Text(_testMessage!, style: const TextStyle(fontSize: 13))),
                  ]),
                ],
                const SizedBox(height: 12),
                Row(children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _testing ? null : _test,
                      child: _testing
                          ? const SizedBox(
                              width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                          : const Text('Test'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(child: FilledButton(onPressed: _save, child: const Text('Save'))),
                ]),
              ],
            ),
          ),
          Row(
            children: [
              const Expanded(child: SectionLabel('Conversation history')),
              IconButton(onPressed: _refreshHistory, icon: const Icon(Icons.refresh_rounded)),
              IconButton(
                tooltip: 'Clear backend history',
                onPressed: _clearHistory,
                icon: const Icon(Icons.delete_outline_rounded, color: AriaColors.danger),
              ),
            ],
          ),
          FutureBuilder<List<HistoryItem>>(
            future: _history,
            builder: (context, snap) {
              if (snap.connectionState != ConnectionState.done) {
                return const Padding(
                  padding: EdgeInsets.all(24),
                  child: Center(child: CircularProgressIndicator()),
                );
              }
              if (snap.hasError) {
                final e = snap.error;
                return ErrorBanner(
                  message: e is ApiException ? e.message : 'Could not load history: $e',
                  onRetry: _refreshHistory,
                );
              }
              final items = snap.data ?? const [];
              if (items.isEmpty) {
                return const Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('No saved conversations yet. Private chats are never listed here.',
                      style: TextStyle(color: AriaColors.textDim)),
                );
              }
              return Column(
                children: [
                  for (final h in items)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: GlassCard(
                        radius: 18,
                        padding: const EdgeInsets.all(14),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            if (h.time != null)
                              Text(h.time!,
                                  style: const TextStyle(fontSize: 11, color: AriaColors.textDim)),
                            if (h.user.isNotEmpty)
                              Padding(
                                padding: const EdgeInsets.only(top: 4),
                                child: Text(h.user,
                                    style: const TextStyle(
                                        fontWeight: FontWeight.w700, color: AriaColors.cyan)),
                              ),
                            if (h.ai.isNotEmpty)
                              Padding(
                                padding: const EdgeInsets.only(top: 4),
                                child: Text(h.ai,
                                    maxLines: 4,
                                    overflow: TextOverflow.ellipsis,
                                    style: const TextStyle(height: 1.35)),
                              ),
                          ],
                        ),
                      ),
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

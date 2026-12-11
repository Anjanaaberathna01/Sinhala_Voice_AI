import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/orb_state.dart';
import '../providers/chat_provider.dart';
import '../providers/nav_provider.dart';
import '../providers/settings_provider.dart';
import '../widgets/aria_robot.dart';
import '../widgets/glass_card.dart';
import '../widgets/message_bubble.dart';
import '../widgets/mic_button.dart';

class ChatScreen extends StatefulWidget {
  const ChatScreen({super.key});

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final _text = TextEditingController();
  final _scroll = ScrollController();
  int _lastCount = 0;
  OrbState _lastOrb = OrbState.idle;

  // Example prompts. They are sent to the real backend, which decides how to
  // handle them (tasks, YouTube, music, files, normal chat, ...).
  static const _suggestions = [
    'ඔයාට කොහොමද?',
    'mage tasks pennanna',
    'Open YouTube',
    'List my authorized files',
  ];

  @override
  void dispose() {
    _text.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _scrollDown() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(_scroll.position.maxScrollExtent,
            duration: const Duration(milliseconds: 300), curve: Curves.easeOut);
      }
    });
  }

  void _send(ChatProvider chat) {
    final t = _text.text;
    if (t.trim().isEmpty) return;
    _text.clear();
    chat.sendText(t);
  }

  @override
  Widget build(BuildContext context) {
    final chat = context.watch<ChatProvider>();
    final settings = context.watch<SettingsProvider>();
    final nav = context.read<NavProvider>();
    final thinking = chat.orb == OrbState.thinking;
    final listening = chat.orb == OrbState.listening;

    if (chat.messages.length != _lastCount || chat.orb != _lastOrb) {
      _lastCount = chat.messages.length;
      _lastOrb = chat.orb;
      _scrollDown();
    }

    return SafeArea(
      bottom: false,
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 10, 12, 6),
            child: Row(
              children: [
                const Icon(Icons.auto_awesome, color: AriaColors.cyan),
                const SizedBox(width: 10),
                const Expanded(
                  child: Text('ARIA Chat', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
                ),
                IconButton(
                  tooltip: settings.privateMode ? 'Private mode on' : 'Private mode off',
                  onPressed: () => settings.setPrivateMode(!settings.privateMode),
                  icon: Icon(
                    settings.privateMode ? Icons.lock_rounded : Icons.lock_open_rounded,
                    color: settings.privateMode ? AriaColors.magenta : AriaColors.textDim,
                  ),
                ),
                IconButton(
                  tooltip: 'Clear this screen',
                  onPressed: chat.messages.isEmpty ? null : chat.clearLocal,
                  icon: const Icon(Icons.delete_sweep_rounded, color: AriaColors.textDim),
                ),
              ],
            ),
          ),
          if (settings.privateMode)
            Container(
              margin: const EdgeInsets.symmetric(horizontal: 20),
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: AriaColors.magenta.fade(.15),
                borderRadius: BorderRadius.circular(14),
              ),
              child: const Row(children: [
                Icon(Icons.lock_rounded, size: 16, color: AriaColors.magenta),
                SizedBox(width: 8),
                Expanded(
                  child: Text('Private mode: this conversation is not saved by the backend.',
                      style: TextStyle(fontSize: 12.5)),
                ),
              ]),
            ),
          Expanded(
            child: chat.messages.isEmpty && !thinking
                ? _EmptyChat(onPick: chat.sendText, suggestions: _suggestions)
                : ListView.builder(
                    controller: _scroll,
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
                    itemCount: chat.messages.length + (thinking ? 1 : 0),
                    itemBuilder: (_, i) {
                      if (i >= chat.messages.length) return const TypingBubble();
                      final m = chat.messages[i];
                      return MessageBubble(
                        message: m,
                        onReplay: () => chat.replay(m),
                        onRetry: m.retryText == null ? null : () => chat.retry(m),
                        onOpenFiles: () => nav.go(kTabFiles),
                      );
                    },
                  ),
          ),
          Container(
            margin: const EdgeInsets.fromLTRB(14, 6, 14, 10),
            padding: const EdgeInsets.fromLTRB(18, 4, 6, 4),
            decoration: BoxDecoration(
              color: Colors.white.fade(.08),
              borderRadius: BorderRadius.circular(32),
              border: Border.all(color: Colors.white.fade(.16)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    controller: _text,
                    minLines: 1,
                    maxLines: 4,
                    enabled: !listening,
                    textInputAction: TextInputAction.send,
                    onSubmitted: (_) => _send(chat),
                    decoration: InputDecoration(
                      border: InputBorder.none,
                      filled: false,
                      hintText: listening
                          ? 'Listening… tap ■ to send'
                          : 'Ask in සිංහල, Singlish or English',
                      hintStyle: const TextStyle(color: AriaColors.textDim),
                    ),
                  ),
                ),
                MicButton(state: chat.orb, size: 46, onTap: chat.toggleMic),
                const SizedBox(width: 6),
                GestureDetector(
                  onTap: thinking || listening ? null : () => _send(chat),
                  child: Container(
                    width: 46,
                    height: 46,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: Colors.white.fade(thinking || listening ? .06 : .16),
                    ),
                    child: const Icon(Icons.send_rounded, size: 20),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _EmptyChat extends StatelessWidget {
  const _EmptyChat({required this.onPick, required this.suggestions});
  final ValueChanged<String> onPick;
  final List<String> suggestions;

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        children: [
          const AriaRobot(size: 170),
          const SizedBox(height: 8),
          const Text('Start a conversation',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
          const SizedBox(height: 6),
          const Text('Type below, tap the mic, or try one of these:',
              style: TextStyle(color: AriaColors.textDim)),
          const SizedBox(height: 16),
          Wrap(
            alignment: WrapAlignment.center,
            spacing: 10,
            runSpacing: 10,
            children: [
              for (final s in suggestions)
                GlassCard(
                  radius: 20,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  onTap: () => onPick(s),
                  child: Text(s, style: const TextStyle(fontSize: 14)),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

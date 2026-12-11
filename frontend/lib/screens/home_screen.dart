import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../models/orb_state.dart';
import '../providers/chat_provider.dart';
import '../providers/nav_provider.dart';
import '../providers/settings_provider.dart';
import '../widgets/aria_orb.dart';
import '../widgets/aria_robot.dart';
import '../widgets/glass_card.dart';
import '../widgets/mic_button.dart';
import '../widgets/state_views.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  static String _status(OrbState s) => switch (s) {
        OrbState.idle => 'Tap the mic and speak',
        OrbState.listening => 'Listening… tap to send',
        OrbState.thinking => 'Thinking…',
        OrbState.speaking => 'Speaking…',
      };

  @override
  Widget build(BuildContext context) {
    final chat = context.watch<ChatProvider>();
    final settings = context.watch<SettingsProvider>();
    final nav = context.read<NavProvider>();
    final size = MediaQuery.of(context).size;
    final orbSize = math.min(size.width * .95, size.height * .4);
    final last = chat.lastReply;

    return SafeArea(
      bottom: false,
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 10, 20, 20),
        child: Column(
          children: [
            Row(
              children: [
                Container(
                  width: 52,
                  height: 52,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    border: Border.all(color: AriaColors.violet.fade(.8), width: 1.5),
                    color: Colors.white.fade(.06),
                  ),
                  child: ClipOval(
                    child: FittedBox(
                      fit: BoxFit.cover,
                      alignment: const Alignment(0, -.7),
                      child: const AriaRobot(size: 140, animate: false),
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                const Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('ARIA', style: TextStyle(fontSize: 13, color: AriaColors.textDim, letterSpacing: 2)),
                      Text('Sinhala Voice AI', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
                    ],
                  ),
                ),
                GestureDetector(
                  onTap: () => settings.setPrivateMode(!settings.privateMode),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 250),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(20),
                      color: settings.privateMode ? AriaColors.magenta.fade(.25) : Colors.white.fade(.07),
                      border: Border.all(
                          color: settings.privateMode ? AriaColors.magenta : Colors.white.fade(.14)),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(settings.privateMode ? Icons.lock_rounded : Icons.lock_open_rounded, size: 16),
                        const SizedBox(width: 6),
                        Text(settings.privateMode ? 'Private' : 'Normal',
                            style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600)),
                      ],
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 18),
            const Text('How can I help you today?',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 26, fontWeight: FontWeight.w800, height: 1.15)),
            const SizedBox(height: 4),
            const Text('මම ඔබට උදව් කරන්නේ කෙසේද?',
                style: TextStyle(color: AriaColors.textDim, fontSize: 14)),
            AriaOrb(size: orbSize, state: chat.orb, level: chat.level),
            Text(_status(chat.orb),
                style: const TextStyle(color: AriaColors.cyan, fontWeight: FontWeight.w600)),
            const SizedBox(height: 16),
            MicButton(state: chat.orb, onTap: chat.toggleMic),
            if (chat.orb == OrbState.listening)
              TextButton(onPressed: chat.cancelRecording, child: const Text('Cancel')),
            if (chat.orb == OrbState.speaking)
              TextButton(onPressed: chat.stopSpeaking, child: const Text('Stop speaking')),
            const SizedBox(height: 18),
            if (chat.lastError != null)
              ErrorBanner(
                message: chat.lastError!,
                onRetry: () => nav.go(kTabSettings),
                actionLabel: 'Server',
              ),
            if (last != null && chat.lastError == null)
              GlassCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Row(children: [
                      Icon(Icons.auto_awesome, size: 16, color: AriaColors.cyan),
                      SizedBox(width: 6),
                      Text('ARIA', style: TextStyle(color: AriaColors.cyan, fontWeight: FontWeight.w700)),
                    ]),
                    const SizedBox(height: 8),
                    Text(last.text, maxLines: 6, overflow: TextOverflow.ellipsis, style: const TextStyle(height: 1.4)),
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        if (last.audioPath != null)
                          TextButton.icon(
                            onPressed: () => chat.replay(last),
                            icon: const Icon(Icons.volume_up_rounded, size: 18),
                            label: const Text('Play'),
                          ),
                        const Spacer(),
                        TextButton(onPressed: () => nav.go(kTabChat), child: const Text('Open chat')),
                      ],
                    ),
                  ],
                ),
              ),
            const SizedBox(height: 14),
            Row(
              children: [
                _QuickCard(icon: Icons.chat_bubble_outline_rounded, label: 'Chat', onTap: () => nav.go(kTabChat)),
                const SizedBox(width: 12),
                _QuickCard(icon: Icons.folder_open_rounded, label: 'Files', onTap: () => nav.go(kTabFiles)),
                const SizedBox(width: 12),
                _QuickCard(icon: Icons.graphic_eq_rounded, label: 'Voice', onTap: () => nav.go(kTabVoice)),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _QuickCard extends StatelessWidget {
  const _QuickCard({required this.icon, required this.label, required this.onTap});
  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: GlassCard(
        onTap: onTap,
        radius: 22,
        padding: const EdgeInsets.symmetric(vertical: 16),
        child: Column(
          children: [
            Icon(icon, color: AriaColors.cyan, size: 26),
            const SizedBox(height: 6),
            Text(label, style: const TextStyle(fontWeight: FontWeight.w600)),
          ],
        ),
      ),
    );
  }
}

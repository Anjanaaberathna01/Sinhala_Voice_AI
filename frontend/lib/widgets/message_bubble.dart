import 'package:flutter/material.dart';

import '../core/theme.dart';
import '../models/chat_message.dart';
import 'file_icon.dart';

class MessageBubble extends StatelessWidget {
  const MessageBubble({
    super.key,
    required this.message,
    this.onReplay,
    this.onRetry,
    this.onOpenFiles,
  });

  final ChatMessage message;
  final VoidCallback? onReplay;
  final VoidCallback? onRetry;
  final VoidCallback? onOpenFiles;

  @override
  Widget build(BuildContext context) {
    final isUser = message.sender == Sender.user;
    final maxW = MediaQuery.of(context).size.width * .8;

    final BoxDecoration deco;
    if (isUser) {
      deco = BoxDecoration(
        gradient: AriaColors.accent,
        borderRadius: const BorderRadius.only(
          topLeft: Radius.circular(20),
          topRight: Radius.circular(20),
          bottomLeft: Radius.circular(20),
          bottomRight: Radius.circular(5),
        ),
        boxShadow: [BoxShadow(color: AriaColors.violet.fade(.35), blurRadius: 14)],
      );
    } else if (message.isError) {
      deco = BoxDecoration(
        color: AriaColors.danger.fade(.14),
        border: Border.all(color: AriaColors.danger.fade(.6)),
        borderRadius: BorderRadius.circular(20),
      );
    } else {
      deco = BoxDecoration(
        color: Colors.white.fade(.08),
        border: Border.all(color: Colors.white.fade(.14)),
        borderRadius: const BorderRadius.only(
          topLeft: Radius.circular(5),
          topRight: Radius.circular(20),
          bottomLeft: Radius.circular(20),
          bottomRight: Radius.circular(20),
        ),
      );
    }

    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: BoxConstraints(maxWidth: maxW),
        child: Container(
          margin: const EdgeInsets.symmetric(vertical: 5),
          padding: const EdgeInsets.fromLTRB(14, 12, 14, 12),
          decoration: deco,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              SelectableText(message.text, style: const TextStyle(fontSize: 15.5, height: 1.4)),
              if (message.files.isNotEmpty) ...[
                const SizedBox(height: 10),
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: [
                    for (final f in message.files.take(6))
                      Chip(
                        avatar: Icon(iconForFile(f), size: 16, color: AriaColors.cyan),
                        label: Text(f.name, overflow: TextOverflow.ellipsis),
                        visualDensity: VisualDensity.compact,
                        backgroundColor: Colors.white.fade(.08),
                        side: BorderSide(color: Colors.white.fade(.14)),
                      ),
                  ],
                ),
                TextButton.icon(
                  onPressed: onOpenFiles,
                  icon: const Icon(Icons.folder_open_rounded, size: 18),
                  label: Text('View all ${message.files.length} in Files'),
                ),
              ],
              if (message.audioPath != null && !isUser)
                InkWell(
                  onTap: onReplay,
                  borderRadius: BorderRadius.circular(12),
                  child: const Padding(
                    padding: EdgeInsets.only(top: 8, right: 8, bottom: 2),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(Icons.volume_up_rounded, size: 18, color: AriaColors.cyan),
                        SizedBox(width: 6),
                        Text('Play again',
                            style: TextStyle(color: AriaColors.cyan, fontSize: 13, fontWeight: FontWeight.w600)),
                      ],
                    ),
                  ),
                ),
              if (message.isError && onRetry != null)
                TextButton.icon(
                  onPressed: onRetry,
                  icon: const Icon(Icons.refresh_rounded, size: 18),
                  label: const Text('Retry'),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class TypingBubble extends StatefulWidget {
  const TypingBubble({super.key});

  @override
  State<TypingBubble> createState() => _TypingBubbleState();
}

class _TypingBubbleState extends State<TypingBubble> with SingleTickerProviderStateMixin {
  late final AnimationController _c =
      AnimationController(vsync: this, duration: const Duration(milliseconds: 1200))..repeat();

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Align(
      alignment: Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 5),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        decoration: BoxDecoration(
          color: Colors.white.fade(.08),
          border: Border.all(color: Colors.white.fade(.14)),
          borderRadius: BorderRadius.circular(20),
        ),
        child: AnimatedBuilder(
          animation: _c,
          builder: (_, __) => Row(
            mainAxisSize: MainAxisSize.min,
            children: List.generate(3, (i) {
              final p = ((_c.value * 3) - i).clamp(0.0, 1.0);
              final lift = (p < .5 ? p : 1 - p) * 2;
              return Container(
                width: 8,
                height: 8,
                margin: EdgeInsets.only(right: i == 2 ? 0 : 6, bottom: lift * 6),
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: AriaColors.cyan.fade(.4 + .6 * lift),
                ),
              );
            }),
          ),
        ),
      ),
    );
  }
}

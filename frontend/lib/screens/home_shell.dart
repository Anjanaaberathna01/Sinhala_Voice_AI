import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../providers/nav_provider.dart';
import '../widgets/aria_background.dart';
import 'chat_screen.dart';
import 'file_manager_screen.dart';
import 'home_screen.dart';
import 'settings_screen.dart';
import 'voice_settings_screen.dart';

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  // Screens are built lazily on first visit so no network calls fire at launch
  // for tabs the user has not opened.
  final Set<int> _built = {kTabHome};

  Widget _tab(int i) {
    if (!_built.contains(i)) return const SizedBox.shrink();
    switch (i) {
      case kTabHome:
        return const HomeScreen();
      case kTabChat:
        return const ChatScreen();
      case kTabFiles:
        return const FileManagerScreen();
      case kTabVoice:
        return const VoiceSettingsScreen();
      default:
        return const SettingsScreen();
    }
  }

  @override
  Widget build(BuildContext context) {
    final nav = context.watch<NavProvider>();
    _built.add(nav.index);

    return PopScope(
      canPop: nav.index == kTabHome,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) nav.go(kTabHome);
      },
      child: AriaBackground(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: IndexedStack(
            index: nav.index,
            children: List.generate(5, _tab),
          ),
          bottomNavigationBar: _NavBar(index: nav.index, onTap: nav.go),
        ),
      ),
    );
  }
}

class _NavBar extends StatelessWidget {
  const _NavBar({required this.index, required this.onTap});
  final int index;
  final ValueChanged<int> onTap;

  static const _items = [
    (Icons.home_rounded, 'Home'),
    (Icons.chat_bubble_rounded, 'Chat'),
    (Icons.folder_rounded, 'Files'),
    (Icons.record_voice_over_rounded, 'Voice'),
    (Icons.tune_rounded, 'More'),
  ];

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      top: false,
      child: Container(
        margin: const EdgeInsets.fromLTRB(14, 0, 14, 10),
        padding: const EdgeInsets.all(6),
        decoration: BoxDecoration(
          color: AriaColors.bg1.fade(.92),
          borderRadius: BorderRadius.circular(30),
          border: Border.all(color: Colors.white.fade(.12)),
          boxShadow: [BoxShadow(color: AriaColors.violet.fade(.25), blurRadius: 24)],
        ),
        child: Row(
          children: [
            for (var i = 0; i < _items.length; i++)
              Expanded(
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: () => onTap(i),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 250),
                    padding: const EdgeInsets.symmetric(vertical: 10),
                    decoration: BoxDecoration(
                      gradient: i == index ? AriaColors.accent : null,
                      borderRadius: BorderRadius.circular(24),
                    ),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(_items[i].$1,
                            size: 22, color: i == index ? Colors.white : AriaColors.textDim),
                        const SizedBox(height: 2),
                        Text(_items[i].$2,
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                              color: i == index ? Colors.white : AriaColors.textDim,
                            )),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

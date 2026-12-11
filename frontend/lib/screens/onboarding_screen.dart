import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/theme.dart';
import '../providers/settings_provider.dart';
import '../widgets/aria_background.dart';
import '../widgets/aria_orb.dart';
import '../widgets/aria_robot.dart';
import '../widgets/glass_card.dart';
import '../widgets/gradient_button.dart';

class OnboardingScreen extends StatefulWidget {
  const OnboardingScreen({super.key});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<OnboardingScreen> {
  final _pages = PageController();
  final _url = TextEditingController();
  int _index = 0;
  static const _last = 2;

  @override
  void initState() {
    super.initState();
    _url.text = context.read<SettingsProvider>().baseUrl;
  }

  @override
  void dispose() {
    _pages.dispose();
    _url.dispose();
    super.dispose();
  }

  Future<void> _finish() async {
    final s = context.read<SettingsProvider>();
    await s.setBaseUrl(_url.text);
    await s.completeOnboarding();
  }

  void _next() {
    if (_index == _last) {
      _finish();
    } else {
      _pages.nextPage(duration: const Duration(milliseconds: 400), curve: Curves.easeOutCubic);
    }
  }

  @override
  Widget build(BuildContext context) {
    final w = MediaQuery.of(context).size.width;
    final hero = math.min(w * .78, 320.0);

    return AriaBackground(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        body: SafeArea(
          child: Column(
            children: [
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: _index == _last ? null : () => _pages.animateToPage(_last,
                      duration: const Duration(milliseconds: 400), curve: Curves.easeOut),
                  child: Text('Skip',
                      style: TextStyle(color: _index == _last ? Colors.transparent : AriaColors.textDim)),
                ),
              ),
              Expanded(
                child: PageView(
                  controller: _pages,
                  onPageChanged: (i) => setState(() => _index = i),
                  children: [
                    _OnboardPage(
                      hero: AriaRobot(size: hero),
                      title: 'Meet ARIA,\nyour Sinhala voice companion',
                      body: 'Talk or type in සිංහල, Singlish or English, and ARIA answers back in a natural Sinhala voice.',
                    ),
                    _OnboardPage(
                      hero: AriaOrb(size: hero),
                      title: 'Just say it',
                      body: 'Tap the microphone. ARIA listens, understands, runs your tasks, music, files and more, then speaks the reply.',
                    ),
                    _OnboardPage(
                      hero: _LockHero(size: hero * .55),
                      title: 'Connect to your ARIA server',
                      body: 'Enter your backend address. Emulator: 10.0.2.2:8000. Real phone: your PC\'s Wi-Fi IP, e.g. 192.168.1.50:8000.',
                      extra: GlassCard(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                        radius: 20,
                        child: TextField(
                          controller: _url,
                          keyboardType: TextInputType.url,
                          autocorrect: false,
                          decoration: const InputDecoration(
                            border: InputBorder.none,
                            icon: Icon(Icons.dns_rounded, color: AriaColors.cyan),
                            hintText: 'http://192.168.1.50:8000',
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(28, 8, 28, 24),
                child: Row(
                  children: [
                    Row(
                      children: List.generate(
                        3,
                        (i) => AnimatedContainer(
                          duration: const Duration(milliseconds: 300),
                          margin: const EdgeInsets.only(right: 6),
                          width: i == _index ? 26 : 8,
                          height: 8,
                          decoration: BoxDecoration(
                            borderRadius: BorderRadius.circular(4),
                            color: i == _index ? AriaColors.cyan : Colors.white.fade(.25),
                          ),
                        ),
                      ),
                    ),
                    const Spacer(),
                    SizedBox(
                      width: 170,
                      child: GradientButton(
                        label: _index == _last ? 'Get Started' : 'Next',
                        icon: _index == _last ? Icons.rocket_launch_rounded : Icons.arrow_forward_rounded,
                        onPressed: _next,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _OnboardPage extends StatelessWidget {
  const _OnboardPage({required this.hero, required this.title, required this.body, this.extra});
  final Widget hero;
  final String title;
  final String body;
  final Widget? extra;

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.symmetric(horizontal: 28),
      child: Column(
        children: [
          const SizedBox(height: 4),
          hero,
          const SizedBox(height: 16),
          Text(title,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w800, height: 1.15)),
          const SizedBox(height: 12),
          Text(body,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 15, color: AriaColors.textDim, height: 1.45)),
          if (extra != null) ...[const SizedBox(height: 20), extra!],
          const SizedBox(height: 12),
        ],
      ),
    );
  }
}

class _LockHero extends StatelessWidget {
  const _LockHero({required this.size});
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        gradient: AriaColors.cool,
        boxShadow: [BoxShadow(color: AriaColors.violet.fade(.7), blurRadius: 50, spreadRadius: 6)],
      ),
      child: Icon(Icons.shield_moon_rounded, size: size * .5, color: Colors.white),
    );
  }
}

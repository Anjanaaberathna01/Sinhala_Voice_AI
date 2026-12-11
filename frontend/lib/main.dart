import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import 'core/theme.dart';
import 'providers/chat_provider.dart';
import 'providers/nav_provider.dart';
import 'providers/settings_provider.dart';
import 'screens/home_shell.dart';
import 'screens/onboarding_screen.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
    statusBarIconBrightness: Brightness.light,
    systemNavigationBarColor: AriaColors.bg0,
    systemNavigationBarIconBrightness: Brightness.light,
  ));

  final settings = SettingsProvider();
  await settings.load();

  runApp(MultiProvider(
    providers: [
      ChangeNotifierProvider<SettingsProvider>.value(value: settings),
      ChangeNotifierProvider<ChatProvider>(create: (_) => ChatProvider(settings)),
      ChangeNotifierProvider<NavProvider>(create: (_) => NavProvider()),
    ],
    child: const AriaApp(),
  ));
}

class AriaApp extends StatelessWidget {
  const AriaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'ARIA',
      debugShowCheckedModeBanner: false,
      theme: buildAriaTheme(),
      home: Consumer<SettingsProvider>(
        builder: (_, s, __) => AnimatedSwitcher(
          duration: const Duration(milliseconds: 600),
          child: s.onboarded
              ? const HomeShell(key: ValueKey('shell'))
              : const OnboardingScreen(key: ValueKey('onboarding')),
        ),
      ),
    );
  }
}

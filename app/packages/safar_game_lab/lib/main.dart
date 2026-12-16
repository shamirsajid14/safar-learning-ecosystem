import 'package:material_ui/material_ui.dart';

import 'game_home.dart';

void main() => runApp(const SafarGameLab());

const ink = Color(0xff213e34);
const cream = Color(0xfffffcf1);

class SafarGameLab extends StatefulWidget {
  const SafarGameLab({super.key, this.onClose});

  final VoidCallback? onClose;

  @override
  State<SafarGameLab> createState() => _SafarGameLabState();
}

class _SafarGameLabState extends State<SafarGameLab> {
  final _navigatorKey = GlobalKey<NavigatorState>();

  @override
  Widget build(BuildContext context) {
    final app = MaterialApp(
      navigatorKey: _navigatorKey,
      onNavigationNotification: widget.onClose == null ? null : (_) => false,
      title: 'Safar Game Lab',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xff347657),
          primary: const Color(0xff246348),
          onSurface: ink,
          surface: cream,
        ),
        scaffoldBackgroundColor: cream,
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            minimumSize: const Size(136, 50),
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
            textStyle: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
      ),
      home: GameHome(onClose: widget.onClose),
    );
    if (widget.onClose == null) return app;
    return NavigatorPopHandler<void>(
      onPopWithResult: (_) => _navigatorKey.currentState?.maybePop(),
      child: app,
    );
  }
}

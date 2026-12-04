import 'package:flutter/material.dart';

import 'color_blocks_page.dart';

/// The instruction, recovery and result screens around a scripted activity.
class ActivityPage extends StatelessWidget {
  const ActivityPage({
    super.key,
    required this.title,
    required this.icon,
    required this.color,
    required this.children,
  });

  final String title;
  final IconData icon;
  final Color color;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => ColorBlocksPage(
    title: title,
    languageSwitch: false,
    maxWidth: 580,
    body: SafarPanel(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SafarMark(icon, color),
          const SizedBox(height: 16),
          ...children,
        ],
      ),
    ),
  );
}

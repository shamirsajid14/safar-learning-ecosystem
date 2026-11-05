import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../api/models.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'avatar_badge.dart';
import 'common.dart';
import 'queue_debug_screen.dart';

/// Placeholder home for the playing child. The week-1 shell replaces it in the
/// next slice.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key, required this.child});

  final ChildSummary child;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = ServicesScope.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.appTitle),
        actions: const [LanguageSwitch(), SizedBox(width: 8)],
      ),
      body: PageBody(
        children: [
          Center(child: AvatarBadge(avatar: child.avatar, size: 96)),
          const SizedBox(height: 16),
          Text(
            l10n.homePlaying(child.name),
            key: const Key('signed-in'),
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.headlineMedium,
          ),
          const SizedBox(height: 32),
          OutlinedButton(
            key: const Key('change-child'),
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(64),
            ),
            onPressed: services.children.stopPlaying,
            child: Text(l10n.homeChangeChild),
          ),
          const SizedBox(height: 16),
          if (kDebugMode && services.queue != null) ...[
            OutlinedButton(
              key: const Key('open-queue'),
              style: OutlinedButton.styleFrom(
                minimumSize: const Size.fromHeight(64),
              ),
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => QueueDebugScreen(childId: child.id),
                ),
              ),
              child: Text(l10n.debugOpenQueue),
            ),
            const SizedBox(height: 16),
          ],
          BigButton(
            key: const Key('sign-out'),
            label: l10n.signOut,
            onPressed: services.auth.signOut,
          ),
        ],
      ),
    );
  }
}

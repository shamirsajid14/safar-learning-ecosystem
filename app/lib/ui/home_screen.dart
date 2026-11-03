import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'common.dart';
import 'queue_debug_screen.dart';

/// Placeholder home for the foundations slice. Onboarding and the week-1 shell
/// replace it in the next slices.
class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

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
          Text(
            l10n.homeSignedIn,
            key: const Key('signed-in'),
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.headlineMedium,
          ),
          const SizedBox(height: 32),
          if (kDebugMode && services.queue != null) ...[
            OutlinedButton(
              key: const Key('open-queue'),
              style: OutlinedButton.styleFrom(
                minimumSize: const Size.fromHeight(64),
              ),
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => const QueueDebugScreen(),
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

import 'dart:async';

import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../events/event_queue.dart';
import '../l10n/gen/app_localizations.dart';
import '../locale_controller.dart';
import '../services.dart';
import 'color_blocks_page.dart';
import 'safar_theme.dart';

void openSettings(BuildContext context) {
  Navigator.of(context)
      .push(MaterialPageRoute<void>(builder: (_) => const SettingsScreen()));
}

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = ServicesScope.of(context);
    final locale = services.locale;
    return ColorBlocksPage(
      title: l10n.settingsTitle,
      onBack: Navigator.of(context).pop,
      languageSwitch: false,
      maxWidth: 620,
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SafarPanel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  l10n.languageLabel,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 10),
                for (final (language, label) in [
                  (AppLanguage.english, l10n.languageEnglish),
                  (AppLanguage.urdu, l10n.languageUrdu),
                  (AppLanguage.romanUrdu, l10n.languageRomanUrdu),
                ])
                  Semantics(
                    selected: language == locale.language,
                    child: ListTile(
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14),
                      ),
                      selected: language == locale.language,
                      selectedTileColor: SafarColors.mint,
                      leading: Icon(
                        language == locale.language
                            ? Icons.check_circle_rounded
                            : Icons.circle_outlined,
                      ),
                      title: Text(label),
                      onTap: () => locale.set(language),
                    ),
                  ),
              ],
            ),
          ),
          if (services.queue case final queue?) ...[
            const SizedBox(height: 16),
            SyncStatusPanel(queue: queue, showWhenClear: true),
          ],
          const SizedBox(height: 16),
          OutlinedButton.icon(
            onPressed: services.auth.signOut,
            icon: const Icon(Icons.logout_rounded),
            label: Text(l10n.signOut),
          ),
        ],
      ),
    );
  }
}

class SyncStatusPanel extends StatelessWidget {
  const SyncStatusPanel({
    super.key,
    required this.queue,
    this.showWhenClear = false,
  });

  final EventQueue queue;
  final bool showWhenClear;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: queue,
    builder: (context, _) {
      final l10n = AppLocalizations.of(context);
      final pending = queue.pendingCount > 0;
      final held = queue.parkedCount > 0;
      final busy = queue.isSyncing;
      if (!showWhenClear && !pending && !held) return const SizedBox.shrink();
      final issue = pending && queue.lastSync?.ok == false;
      final message = busy
          ? l10n.syncSending
          : issue
          ? (queue.lastSync!.error == ApiErrorKind.network
                ? l10n.todaySaved
                : l10n.syncUnavailable)
          : pending
          ? l10n.syncPending
          : held
          ? l10n.syncHeld
          : l10n.syncClear;
      return SafarPanel(
        color: issue || held ? SafarColors.peach : SafarColors.mint,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Icon(issue ? Icons.cloud_off_rounded : Icons.sync_rounded),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    l10n.syncTitle,
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 6),
            Semantics(liveRegion: true, child: Text(message)),
            if (held && (pending || busy)) Text(l10n.syncHeld),
            if (pending || busy) ...[
              const SizedBox(height: 8),
              if (busy)
                LinearProgressIndicator(semanticsLabel: l10n.syncSending)
              else
                Align(
                  alignment: AlignmentDirectional.centerEnd,
                  child: OutlinedButton(
                    onPressed: () => unawaited(queue.syncNow()),
                    child: Text(issue ? l10n.tryAgain : l10n.syncNow),
                  ),
                ),
            ],
          ],
        ),
      );
    },
  );
}

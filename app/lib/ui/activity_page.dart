import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'activity_clay.dart';
import 'color_blocks_page.dart';
import 'common.dart';
import 'safar_theme.dart';

/// The instruction, recovery and result screens around a scripted activity.
class ActivityPage extends StatelessWidget {
  const ActivityPage({
    super.key,
    required this.title,
    required this.icon,
    required this.color,
    required this.children,
    this.art,
  });

  final String title;
  final IconData icon;
  final Color color;
  final List<Widget> children;
  final ActivityArt? art;

  @override
  Widget build(BuildContext context) => ColorBlocksPage(
    title: title,
    languageSwitch: false,
    maxWidth: 580,
    body: Builder(
      builder: (context) => Theme(
        data: clayControls(context),
        child: ClayPanel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (art case final art? when !clayCalm(context))
                ClayArtwork(art)
              else
                ClayEntrance(
                  child: SafarMark(
                    icon,
                    clayCalm(context) ? SafarColors.sand : color,
                  ),
                ),
              const SizedBox(height: 16),
              ...children,
            ],
          ),
        ),
      ),
    ),
  );
}

/// Reusable play shell shared across scripted activities for instructions,
/// explicit pause/resume, storage-error retry, active play chrome, and results.
class ActivityPlayShell extends StatelessWidget {
  const ActivityPlayShell({
    super.key,
    required this.title,
    required this.icon,
    required this.color,
    required this.instructions,
    required this.art,
    required this.doneStatus,
    required this.ready,
    required this.paused,
    required this.hasProgress,
    required this.saving,
    required this.hasUnsavedError,
    required this.onStartOrResume,
    required this.onPause,
    required this.onQuit,
    required this.onRetrySave,
    required this.onFinish,
    required this.playBody,
    this.startButtonKey,
    this.stopButtonKey,
    this.finishButtonKey,
    this.showStopInPlay = true,
    this.showSavingSpinnerOnUnsaved = false,
    this.practice,
    this.playStatus,
    this.resumeDetail,
    this.resultArt,
  });

  final String title;
  final IconData icon;
  final Color color;
  final String instructions;
  final ActivityArt art;

  /// `'completed'`, `'quit'`, or `null` while active.
  final String? doneStatus;
  final bool ready;
  final bool paused;
  final bool hasProgress;
  final bool saving;
  final bool hasUnsavedError;
  final VoidCallback onStartOrResume;
  final VoidCallback? onPause;
  final VoidCallback onQuit;
  final VoidCallback onRetrySave;
  final VoidCallback onFinish;
  final Widget playBody;
  final Key? startButtonKey;
  final Key? stopButtonKey;
  final Key? finishButtonKey;
  final bool showStopInPlay;
  final bool showSavingSpinnerOnUnsaved;
  final Widget? practice;
  final Widget? playStatus;
  final String? resumeDetail;
  final Widget? resultArt;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final done = doneStatus != null;
    final stageTint = switch (art) {
      ActivityArt.stars => const Color(0xFFDCE6FF),
      ActivityArt.pond => const Color(0xFFD0EFEA),
      ActivityArt.words => const Color(0xFFEEE0FF),
      ActivityArt.pattern => const Color(0xFFFFEDD5),
      ActivityArt.speech => SafarColors.ivory,
    };
    final showCard =
        done ||
        (hasUnsavedError && (!saving || showSavingSpinnerOnUnsaved)) ||
        (ready && !saving);

    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (popped, _) {
        if (popped) return;
        if (done) {
          onFinish();
        } else {
          onQuit();
        }
      },
      child: showCard
          ? ActivityPage(
              title: switch (doneStatus) {
                'completed' => l10n.gameComplete,
                'quit' => l10n.gameStopped,
                _ => title,
              },
              icon: done ? Icons.check_rounded : icon,
              color: color,
              art: !done && !hasProgress && !paused && !hasUnsavedError
                  ? art
                  : null,
              children: [
                if (done) ...[
                  if (resultArt case final art?) art,
                  _OfflinePlayBanner(l10n: l10n, showPending: true),
                  ClayEntrance(
                    child: Text(
                      l10n.starsEffort,
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                  ),
                  const SizedBox(height: 16),
                  BigButton(
                    key: finishButtonKey,
                    label: l10n.todayBack,
                    onPressed: onFinish,
                  ),
                ] else if (hasUnsavedError) ...[
                  if (saving)
                    Center(
                      child: CircularProgressIndicator(
                        semanticsLabel: l10n.loadingLabel,
                      ),
                    )
                  else ...[
                    SafarNotice(l10n.starsStorageError, error: true),
                    const SizedBox(height: 12),
                    BigButton(label: l10n.tryAgain, onPressed: onRetrySave),
                  ],
                ] else ...[
                  if (paused) ...[
                    Text(l10n.gamePaused, textAlign: TextAlign.center),
                    if (playStatus case final status?) status,
                    _OfflinePlayBanner(l10n: l10n, showPending: true),
                  ],
                  if (resumeDetail case final detail?)
                    Text(detail, textAlign: TextAlign.center),
                  Text(instructions, textAlign: TextAlign.center),
                  if (!paused && !hasProgress && practice != null) ...[
                    const SizedBox(height: 8),
                    practice!,
                  ],
                  const SizedBox(height: 16),
                  BigButton(
                    key: startButtonKey,
                    label: !hasProgress && !paused
                        ? l10n.starsReady
                        : l10n.todayContinue,
                    onPressed: onStartOrResume,
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton(
                    key: stopButtonKey,
                    onPressed: onQuit,
                    child: Text(l10n.starsStop),
                  ),
                ],
              ],
            )
          : Theme(
              data: clayControls(context),
              child: Scaffold(
                backgroundColor: clayCalm(context)
                    ? SafarColors.paper
                    : SafarColors.ivory,
                appBar: AppBar(
                  backgroundColor: clayCalm(context)
                      ? SafarColors.sand
                      : Color.lerp(
                          SafarColors.ivory,
                          SafarColors.lavender,
                          .65,
                        ),
                  foregroundColor: SafarColors.navy,
                  title: Text(
                    title,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                  automaticallyImplyLeading: false,
                  actions: [
                    if (onPause != null)
                      IconButton.filledTonal(
                        key: const Key('activity-pause'),
                        tooltip: l10n.gamePause,
                        onPressed: saving ? null : onPause,
                        icon: const Icon(Icons.pause_rounded),
                      ),
                    const SizedBox(width: 4),
                  ],
                ),
                body: DecoratedBox(
                  decoration: BoxDecoration(
                    gradient: clayCalm(context)
                        ? null
                        : LinearGradient(
                            begin: Alignment.topCenter,
                            end: Alignment.bottomCenter,
                            colors: [stageTint, SafarColors.ivory],
                          ),
                  ),
                  child: PageBody(
                    activityLayout: true,
                    maxWidth: 720,
                    children: [
                      if (playStatus case final status?) ...[
                        status,
                        const SizedBox(height: 10),
                      ],
                      ClayPanel(
                        padding: 0,
                        tint: stageTint,
                        child: Theme(data: SafarTheme.trial, child: playBody),
                      ),
                      _OfflinePlayBanner(l10n: l10n),
                      if (showStopInPlay) ...[
                        const SizedBox(height: 24),
                        OutlinedButton(
                          key: stopButtonKey,
                          onPressed: saving ? null : onQuit,
                          child: Text(l10n.starsStop),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
    );
  }
}

class _OfflinePlayBanner extends StatelessWidget {
  const _OfflinePlayBanner({required this.l10n, this.showPending = false});

  final AppLocalizations l10n;
  final bool showPending;

  @override
  Widget build(BuildContext context) {
    final queue = ServicesScope.maybeOf(context)?.queue;
    if (queue == null) return const SizedBox.shrink();
    return ListenableBuilder(
      listenable: queue,
      builder: (context, _) {
        final offline =
            queue.consecutiveFailures > 0 ||
            (queue.lastSync != null &&
                !queue.lastSync!.ok &&
                queue.lastSync!.error == ApiErrorKind.network);
        if (!offline && (!showPending || queue.pendingCount == 0)) {
          return const SizedBox.shrink();
        }
        return Padding(
          padding: const EdgeInsets.only(top: 12),
          child: SafarNotice(
            queue.pendingCount > 0
                ? offline
                      ? l10n.syncPending
                      : l10n.syncPendingCount(queue.pendingCount)
                : l10n.errorNoConnection,
            key: const Key('activity-offline-banner'),
          ),
        );
      },
    );
  }
}

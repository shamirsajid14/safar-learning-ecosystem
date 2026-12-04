import 'package:flutter/material.dart';

import '../api/models.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'color_blocks_page.dart';
import 'common.dart';
import 'safar_theme.dart';
import 'settings_screen.dart';

void openWeek1Progress(BuildContext context, ChildSummary child) {
  Navigator.of(context).push(
    MaterialPageRoute<void>(builder: (_) => Week1ProgressScreen(child: child)),
  );
}

class Week1ProgressScreen extends StatefulWidget {
  const Week1ProgressScreen({super.key, required this.child});

  final ChildSummary child;

  @override
  State<Week1ProgressScreen> createState() => _Week1ProgressScreenState();
}

class _Week1ProgressScreenState extends State<Week1ProgressScreen> {
  Future<Week1Progress>? _progress;

  Future<Week1Progress> _load() =>
      ServicesScope.of(context).api.week1Progress(widget.child.id);

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _progress ??= _load();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final queue = ServicesScope.of(context).queue;
    return ColorBlocksPage(
      title: l10n.week1ProgressTitle,
      subtitle: Text(widget.child.name),
      onBack: Navigator.of(context).pop,
      body: FutureBuilder<Week1Progress>(
        future: _progress,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return Center(
              child: CircularProgressIndicator(
                semanticsLabel: l10n.loadingLabel,
              ),
            );
          }
          if (snapshot.hasError) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                SafarNotice(
                  apiErrorMessage(l10n, snapshot.error!),
                  error: true,
                ),
                const SizedBox(height: 16),
                BigButton(
                  label: l10n.tryAgain,
                  onPressed: () => setState(() {
                    _progress = _load();
                  }),
                ),
              ],
            );
          }
          final progress = snapshot.requireData;
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              if (progress.completedDayIndices.isEmpty)
                Padding(
                  padding: const EdgeInsets.only(bottom: 12),
                  child: SafarPanel(
                    color: SafarColors.lavender,
                    child: Text(l10n.week1NoDays),
                  ),
                ),
              for (var day = 1; day <= progress.totalDays; day++)
                Card(
                  margin: const EdgeInsets.only(bottom: 8),
                  color: progress.completedDayIndices.contains(day)
                      ? SafarColors.mint
                      : SafarColors.paper,
                  child: ListTile(
                    key: Key('progress-day-$day'),
                    leading: Icon(
                      progress.completedDayIndices.contains(day)
                          ? Icons.check_circle
                          : Icons.circle_outlined,
                    ),
                    title: Text(l10n.week1Day(day)),
                    subtitle: Text(
                      progress.completedDayIndices.contains(day)
                          ? l10n.week1Complete
                          : l10n.week1NotComplete,
                    ),
                  ),
                ),
              if (queue != null) SyncStatusPanel(queue: queue),
            ],
          );
        },
      ),
    );
  }
}

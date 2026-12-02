import 'package:flutter/material.dart';

import '../api/models.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'common.dart';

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
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.week1ProgressTitle),
        actions: const [LanguageSwitch()],
      ),
      body: FutureBuilder<Week1Progress>(
        future: _progress,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return PageBody(
              children: [
                Text(apiErrorMessage(l10n, snapshot.error!)),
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
          return PageBody(
            children: [
              Text(widget.child.name, style: theme.textTheme.headlineSmall),
              if (progress.completedDayIndices.isEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(l10n.week1NoDays),
                ),
              const SizedBox(height: 16),
              for (var day = 1; day <= progress.totalDays; day++)
                Card(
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
            ],
          );
        },
      ),
    );
  }
}

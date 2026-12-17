import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';

import '../../api/dashboard_models.dart';
import '../../comfort_controller.dart';
import '../../l10n/gen/app_localizations.dart';
import '../activity_clay.dart';
import '../activity_page.dart';
import '../activity_play_details.dart';
import '../audio_capture_panel.dart';
import '../color_blocks_page.dart';
import '../common.dart';
import '../safar_theme.dart';
import 'lesson.dart';
import 'week1_local_screen.dart' show LocalRun;

class LocalComfortActivity extends StatefulWidget {
  const LocalComfortActivity({super.key, required this.run});

  final LocalRun run;

  @override
  State<LocalComfortActivity> createState() => _LocalComfortActivityState();
}

class _LocalComfortActivityState extends State<LocalComfortActivity> {
  bool _busy = false;
  bool _failed = false;
  late ComfortPreferences _preferences;

  ComfortController get _comfort => widget.run.launch.comfort;

  @override
  void initState() {
    super.initState();
    _preferences = _comfort.prefs;
  }

  Future<void> _finish({bool skip = false}) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _failed = false;
    });
    try {
      if (skip) {
        await widget.run.record('skip', 'skip');
        if (mounted) Navigator.of(context).pop('skipped');
        return;
      }
      final before = _comfort.prefs.toJson();
      for (final entry in _preferences.toJson().entries) {
        if (before[entry.key] == entry.value) continue;
        final setting = entry.key == 'sound_enabled' ? 'sound' : entry.key;
        final value = entry.value == true ? 'on' : 'off';
        await widget.run.record('setting-$setting-$value', 'setting_changed', {
          'setting': setting,
          'value': value,
        });
      }
      await _comfort.store.write(jsonEncode(_preferences.toJson()));
      await _comfort.load();
      await widget.run.record('complete', 'complete');
      if (mounted) Navigator.of(context).pop('completed');
    } on Exception {
      if (mounted)
        setState(() {
          _busy = false;
          _failed = true;
        });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (popped, _) {
        if (!popped) unawaited(_finish(skip: true));
      },
      child: ActivityPage(
        title: l10n.activitySensory,
        icon: Icons.tune_rounded,
        color: SafarColors.mint,
        children: [
          Text(l10n.week1ComfortIntro, textAlign: TextAlign.center),
          const SizedBox(height: 12),
          for (final setting in [
            (
              l10n.comfortCalmMode,
              l10n.comfortCalmModeHelp,
              _preferences.calmMode,
              (bool value) => _preferences.copyWith(calmMode: value),
            ),
            (
              l10n.comfortReducedMotion,
              l10n.comfortReducedMotionHelp,
              _preferences.reducedMotion,
              (bool value) => _preferences.copyWith(reducedMotion: value),
            ),
            (
              l10n.comfortLargeText,
              l10n.comfortLargeTextHelp,
              _preferences.largeText,
              (bool value) => _preferences.copyWith(largeText: value),
            ),
            (
              l10n.comfortSound,
              l10n.comfortSoundHelp,
              _preferences.soundEnabled,
              (bool value) => _preferences.copyWith(soundEnabled: value),
            ),
          ])
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(setting.$1),
              subtitle: Text(setting.$2),
              value: setting.$3,
              onChanged: _busy
                  ? null
                  : (value) => setState(() => _preferences = setting.$4(value)),
            ),
          if (_failed) SafarNotice(l10n.starsStorageError, error: true),
          const SizedBox(height: 12),
          BigButton(
            key: const Key('local-comfort-done'),
            label: l10n.todayDone,
            busy: _busy,
            onPressed: _finish,
          ),
          TextButton(
            onPressed: _busy ? null : () => _finish(skip: true),
            child: Text(l10n.todaySkip),
          ),
        ],
      ),
    );
  }
}

const _naming = <(String, Object)>[
  ('cat', '🐈'),
  ('sun', Icons.wb_sunny_rounded),
  ('ball', Icons.sports_soccer_rounded),
  ('tree', Icons.park_rounded),
  ('book', Icons.menu_book_rounded),
  ('bus', Icons.directions_bus_rounded),
  ('fish', '🐟'),
  ('star', Icons.star_rounded),
  ('apple', '🍎'),
  ('house', Icons.home_rounded),
  ('flower', Icons.local_florist_rounded),
  ('key', Icons.key_rounded),
  ('boat', Icons.directions_boat_rounded),
  ('cup', Icons.local_cafe_rounded),
  ('shoe', '👟'),
];

final _retell = [
  (
    Icons.park_rounded,
    copy(
      'A child visits the park.',
      'ایک بچہ پارک جاتا ہے۔',
      'Aik bacha park jata hai.',
    ),
  ),
  (
    Icons.cloud_rounded,
    copy(
      'Dark clouds gather.',
      'کالے بادل چھا جاتے ہیں۔',
      'Kaalay badal chha jatay hain.',
    ),
  ),
  (
    Icons.water_drop_rounded,
    copy(
      'Rain starts to fall.',
      'بارش شروع ہو جاتی ہے۔',
      'Barish shuru ho jati hai.',
    ),
  ),
  (
    Icons.umbrella_rounded,
    copy(
      'A friend shares an umbrella.',
      'ایک دوست چھتری میں جگہ دیتا ہے۔',
      'Aik dost chhatri mein jagah deta hai.',
    ),
  ),
  (
    Icons.wb_sunny_rounded,
    copy('The sun comes out.', 'سورج نکل آتا ہے۔', 'Sooraj nikal aata hai.'),
  ),
  (
    Icons.sports_soccer_rounded,
    copy(
      'They play together.',
      'وہ مل کر کھیلتے ہیں۔',
      'Woh mil kar kheltay hain.',
    ),
  ),
];

class LocalRecordingActivity extends StatefulWidget {
  const LocalRecordingActivity({super.key, required this.run});

  final LocalRun run;

  @override
  State<LocalRecordingActivity> createState() => _LocalRecordingActivityState();
}

class _LocalRecordingActivityState extends State<LocalRecordingActivity> {
  int _index = 0;
  int? _resumedIndex;
  bool _busy = false;
  bool _error = false;
  MediaAttachment? _attachment;

  LocalRun get _run => widget.run;
  bool get _isRetell => _run.launch.activity == 'retell_the_story';
  int get _total => _isRetell ? 1 : _naming.length;
  String get _item => _isRetell ? 'park-story' : _naming[_index].$1;

  @override
  void initState() {
    super.initState();
    while (_index < _total &&
        (_run.saved('clip-$_item') || _run.saved('skip-$_item'))) {
      _index++;
    }
    if (_index > 0 && _index < _total) _resumedIndex = _index;
  }

  Future<void> _continue({bool leave = false}) async {
    final attachment = _attachment;
    if (_busy || attachment == null) return;
    setState(() {
      _busy = true;
      _error = false;
    });
    try {
      await _run.record('clip-$_item', 'audio_captured', {
        'storage_key': attachment.storageKey,
        if (!_isRetell) 'item_id': _item,
        if (_isRetell) 'duration_ms': attachment.durationMs,
      });
      if (!mounted) return;
      setState(() {
        _attachment = null;
        _busy = false;
        _index++;
      });
      if (leave && mounted) {
        if (_index >= _total) {
          Navigator.of(context).pop('completed');
        } else {
          await _skip();
        }
      }
    } on Exception {
      if (mounted)
        setState(() {
          _error = true;
          _busy = false;
        });
    }
  }

  Future<void> _skipPicture() async {
    if (_isRetell || _busy || _index >= _total || _attachment != null) return;
    setState(() {
      _busy = true;
      _error = false;
    });
    try {
      await _run.record('skip-$_item', 'skip');
      if (mounted) setState(() => _index++);
    } on Exception {
      if (mounted) setState(() => _error = true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _skip() async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = false;
    });
    try {
      await _run.record('skip', 'skip');
      if (mounted) Navigator.of(context).pop('skipped');
    } on Exception {
      if (mounted)
        setState(() {
          _error = true;
          _busy = false;
        });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final finished = _index >= _total;
    final instruction = _isRetell
        ? copy(
            'Look at the pictures. Tell the story in your own words.',
            'تصویریں دیکھیں۔ کہانی اپنے الفاظ میں سنائیں۔',
            'Tasveerein dekhein. Kahani apne alfaaz mein sunayein.',
          )
        : copy(
            'Say what you see in the picture.',
            'تصویر میں جو نظر آئے اس کا نام بتائیں۔',
            'Tasveer mein jo nazar aaye us ka naam batayein.',
          );
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (didPop) return;
        if (finished) {
          Navigator.of(context).pop('completed');
        } else if (_attachment != null) {
          unawaited(_continue(leave: true));
        } else {
          unawaited(_skip());
        }
      },
      child: ActivityPage(
        title: activityLabel(l10n, _run.launch.activity),
        color: SafarColors.lavender,
        icon: Icons.mic_rounded,
        children: [
          if (finished)
            BigButton(
              label: l10n.todayDone,
              onPressed: () => Navigator.of(context).pop('completed'),
            )
          else ...[
            if (_isRetell)
              ActivityOptions(
                spacing: 8,
                children: [
                  for (final (index, scene) in _retell.indexed)
                    Semantics(
                      label: localProgress(locale, index + 1, _retell.length),
                      container: true,
                      child: ClayPanel(
                        padding: 8,
                        tint: const Color(0xFFEADFFF),
                        child: Column(
                          children: [
                            Wrap(
                              spacing: 8,
                              alignment: WrapAlignment.center,
                              crossAxisAlignment: WrapCrossAlignment.center,
                              children: [
                                ExcludeSemantics(
                                  child: CircleAvatar(
                                    radius: 12,
                                    child: Text('${index + 1}'),
                                  ),
                                ),
                                ExcludeSemantics(
                                  child: ClayTrialIcon(
                                    scene.$1,
                                    size: 56,
                                    tint: const Color(0xFF7051A3),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 6),
                            Text(
                              localText(locale, scene.$2),
                              textAlign: TextAlign.center,
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
              )
            else ...[
              Text(
                localProgress(locale, _index + 1, _total),
                textAlign: TextAlign.center,
              ),
              if (_resumedIndex == _index)
                Semantics(
                  liveRegion: true,
                  child: Text(
                    l10n.week1ResumePicture(_index + 1),
                    textAlign: TextAlign.center,
                  ),
                ),
              const SizedBox(height: 12),
              ClayPanel(
                tint: SafarColors.ivory,
                padding: 10,
                child: Center(
                  child: ExcludeSemantics(
                    child: switch (_naming[_index].$2) {
                      final IconData icon => ClayTrialIcon(
                        icon,
                        size: 116,
                        tint: const Color(0xFF7051A3),
                      ),
                      final String picture => Text(
                        picture,
                        style: const TextStyle(fontSize: 92),
                      ),
                      _ => const SizedBox.shrink(),
                    },
                  ),
                ),
              ),
            ],
            const SizedBox(height: 12),
            AudioCapturePanel(
              key: ValueKey(_item),
              childId: _run.launch.childId,
              activityRunId: _run.launch.runId,
              clipKey: 'local-$_item',
              promptText: localText(locale, instruction),
              onAttached: (clip) => setState(() => _attachment = clip),
              onSkipped: _skip,
              onSkipItem: _isRetell ? null : _skipPicture,
            ),
            if (_error) SafarNotice(l10n.starsStorageError, error: true),
            if (_attachment != null)
              BigButton(
                key: const Key('local-recording-continue'),
                label: l10n.todayContinue,
                busy: _busy,
                onPressed: _continue,
              )
            else if (_error)
              TextButton(
                onPressed: _busy ? null : _skip,
                child: Text(l10n.audioSkipNeutral),
              ),
          ],
        ],
      ),
    );
  }
}

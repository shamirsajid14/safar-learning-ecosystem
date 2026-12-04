import 'dart:async';

import 'package:flutter/material.dart';

import '../api/models.dart';
import '../auth/auth_controller.dart';
import '../children_controller.dart';
import '../l10n/gen/app_localizations.dart';
import '../onboarding/onboarding_controller.dart';
import '../services.dart';
import 'avatar_badge.dart';
import 'color_blocks_page.dart';
import 'common.dart';
import 'home_screen.dart';
import 'onboarding/labels.dart';
import 'onboarding/onboarding_flow.dart';
import 'safar_theme.dart';
import 'settings_screen.dart';
import 'week1_progress_screen.dart';

/// After sign-in: onboarding when there are no children yet, otherwise "who is
/// playing?", then the playing child's home.
class ChildrenGate extends StatelessWidget {
  const ChildrenGate({super.key});

  @override
  Widget build(BuildContext context) {
    final services = ServicesScope.of(context);
    final children = services.children;
    return ListenableBuilder(
      listenable: children,
      builder: (context, _) {
        switch (children.status) {
          case ChildrenStatus.idle:
          case ChildrenStatus.loading:
            if (children.children.isEmpty) {
              return const Scaffold(
                body: Center(child: CircularProgressIndicator()),
              );
            }
          case ChildrenStatus.failed:
            return _LoadFailed(
              onRetry: () async {
                final auth = services.auth;
                if (auth.user == null) await auth.restore();
                if (auth.status == AuthStatus.signedIn) {
                  await children.refresh();
                }
              },
            );
          case ChildrenStatus.loaded:
            break;
        }
        if (children.children.isEmpty) {
          return const _FirstChildOnboarding();
        }
        final playing = children.playing;
        if (playing != null) {
          return HomeScreen(key: ValueKey(playing.id), child: playing);
        }
        return const ChildPickerScreen();
      },
    );
  }
}

class _LoadFailed extends StatelessWidget {
  const _LoadFailed({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return ColorBlocksPage(
      title: l10n.appTitle,
      maxWidth: 520,
      body: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SafarMark(Icons.cloud_off_rounded, SafarColors.peach),
          const SizedBox(height: 16),
          SafarNotice(
            l10n.errorNoConnection,
            key: const Key('children-failed'),
            error: true,
          ),
          const SizedBox(height: 24),
          BigButton(label: l10n.tryAgain, onPressed: onRetry),
        ],
      ),
    );
  }
}

/// Builds an [OnboardingController] for the signed-in user and shows the flow.
class OnboardingHost extends StatefulWidget {
  const OnboardingHost({
    super.key,
    required this.forSibling,
    required this.onDone,
    this.onLeave,
  });

  final bool forSibling;
  final VoidCallback onDone;
  final VoidCallback? onLeave;

  @override
  State<OnboardingHost> createState() => _OnboardingHostState();
}

class _OnboardingHostState extends State<OnboardingHost> {
  OnboardingController? _controller;
  bool _starting = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_starting) {
      _starting = true;
      unawaited(_start());
    }
  }

  Future<void> _start() async {
    final services = ServicesScope.of(context);
    final user = services.auth.user;
    if (user == null) return;
    final controller = OnboardingController(
      api: services.api,
      store: services.onboardingStore,
      userId: user.id,
      phone: user.phone,
      forSibling: widget.forSibling,
    );
    await controller.load();
    if (!mounted) {
      controller.dispose();
      return;
    }
    setState(() => _controller = controller);
    unawaited(controller.prefillGuardian());
  }

  @override
  void dispose() {
    _controller?.dispose();
    super.dispose();
  }

  Future<void> _done(OnboardingResult result) async {
    final services = ServicesScope.of(context);
    await services.locale.suggestFromHomeLanguages(
      _controller!.answers.homeLanguages,
    );
    await services.children.refresh();
    if (mounted) widget.onDone();
  }

  @override
  Widget build(BuildContext context) {
    final controller = _controller;
    if (controller == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return OnboardingFlow(
      controller: controller,
      onDone: _done,
      onLeave: widget.onLeave,
    );
  }
}

class _FirstChildOnboarding extends StatelessWidget {
  const _FirstChildOnboarding();

  @override
  Widget build(BuildContext context) =>
      OnboardingHost(forSibling: false, onDone: () {});
}

class ChildPickerScreen extends StatelessWidget {
  const ChildPickerScreen({super.key});

  void _addChild(BuildContext context) {
    final navigator = Navigator.of(context);
    navigator.push(
      MaterialPageRoute<void>(
        builder: (_) => OnboardingHost(
          forSibling: true,
          onDone: navigator.pop,
          onLeave: navigator.pop,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final services = ServicesScope.of(context);
    return ListenableBuilder(
      listenable: services.children,
      builder: (context, _) => _build(context, l10n, services),
    );
  }

  Widget _build(
    BuildContext context,
    AppLocalizations l10n,
    Services services,
  ) {
    final kids = services.children.children;
    const colors = [SafarColors.mint, SafarColors.peach, SafarColors.lavender];
    return ColorBlocksPage(
      title: l10n.pickerTitle,
      body: Column(
        children: [
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth;
              final tileWidth = width < 500 ? width : (width - 16) / 2;
              return Wrap(
                alignment: WrapAlignment.center,
                spacing: 16,
                runSpacing: 16,
                children: [
                  for (final (index, child) in kids.indexed)
                    SizedBox(
                      width: tileWidth,
                      child: _ChildCard(
                        child: child,
                        color: colors[index % colors.length],
                        onTap: () => services.children.play(child),
                        onProgress: services.auth.user?.role == 'guardian'
                            ? () => openWeek1Progress(context, child)
                            : null,
                      ),
                    ),
                ],
              );
            },
          ),
          const SizedBox(height: 24),
          Wrap(
            alignment: WrapAlignment.center,
            spacing: 12,
            runSpacing: 8,
            children: [
              OutlinedButton.icon(
                key: const Key('add-child'),
                icon: const Icon(Icons.add_rounded),
                label: Text(l10n.pickerAddChild),
                onPressed: () => _addChild(context),
              ),
              TextButton(
                onPressed: () => openSettings(context),
                child: Text(l10n.settingsTitle),
              ),
              TextButton(
                key: const Key('picker-sign-out'),
                onPressed: services.auth.signOut,
                child: Text(l10n.signOut),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _ChildCard extends StatelessWidget {
  const _ChildCard({
    required this.child,
    required this.color,
    required this.onTap,
    this.onProgress,
  });

  final ChildSummary child;
  final Color color;
  final VoidCallback onTap;
  final VoidCallback? onProgress;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    return Material(
      color: color,
      borderRadius: BorderRadius.circular(28),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          InkWell(
            key: Key('child-${child.id}'),
            onTap: onTap,
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Row(
                children: [
                  AvatarBadge(avatar: child.avatar, size: 68, monochrome: true),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(child.name, style: theme.textTheme.titleLarge),
                        Text(l10n.ageBandLabel(child.ageBand)),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  const Icon(
                    Icons.arrow_forward_rounded,
                    color: SafarColors.navy,
                  ),
                ],
              ),
            ),
          ),
          if (onProgress != null)
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
              child: Align(
                alignment: AlignmentDirectional.centerEnd,
                child: FilledButton.icon(
                  key: Key('view-progress-${child.id}'),
                  style: FilledButton.styleFrom(
                    backgroundColor: SafarColors.ivory,
                    foregroundColor: SafarColors.navy,
                  ),
                  icon: const Icon(Icons.bar_chart_rounded),
                  onPressed: onProgress,
                  label: Text(l10n.viewProgress, textAlign: TextAlign.center),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

import 'dart:async';

import 'package:flutter/material.dart';

import '../api/models.dart';
import '../children_controller.dart';
import '../l10n/gen/app_localizations.dart';
import '../onboarding/onboarding_controller.dart';
import '../services.dart';
import 'avatar_badge.dart';
import 'common.dart';
import 'home_screen.dart';
import 'onboarding/labels.dart';
import 'onboarding/onboarding_flow.dart';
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
            return _LoadFailed(onRetry: children.refresh);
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
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.appTitle),
        actions: const [LanguageSwitch(), SizedBox(width: 8)],
      ),
      body: PageBody(
        children: [
          Text(
            l10n.errorNoConnection,
            key: const Key('children-failed'),
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleLarge,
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
    widget.onDone();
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
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.pickerTitle),
        actions: const [LanguageSwitch(), SizedBox(width: 8)],
      ),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 720),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Wrap(
                    alignment: WrapAlignment.center,
                    spacing: 16,
                    runSpacing: 16,
                    children: [
                      for (final child in kids)
                        _ChildCard(
                          child: child,
                          onTap: () => services.children.play(child),
                          onProgress: services.auth.user?.role == 'guardian'
                              ? () => Navigator.of(context).push(
                                  MaterialPageRoute<void>(
                                    builder: (_) =>
                                        Week1ProgressScreen(child: child),
                                  ),
                                )
                              : null,
                        ),
                    ],
                  ),
                  const SizedBox(height: 32),
                  OutlinedButton.icon(
                    key: const Key('add-child'),
                    style: OutlinedButton.styleFrom(
                      minimumSize: const Size.fromHeight(64),
                      textStyle: const TextStyle(fontSize: 20),
                    ),
                    icon: const Icon(Icons.add),
                    label: Text(l10n.pickerAddChild),
                    onPressed: () => _addChild(context),
                  ),
                  const SizedBox(height: 16),
                  TextButton(
                    key: const Key('picker-sign-out'),
                    onPressed: services.auth.signOut,
                    child: Text(l10n.signOut),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ChildCard extends StatelessWidget {
  const _ChildCard({required this.child, required this.onTap, this.onProgress});

  final ChildSummary child;
  final VoidCallback onTap;
  final VoidCallback? onProgress;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final theme = Theme.of(context);
    return SizedBox(
      width: 200,
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: Column(
          children: [
            InkWell(
              key: Key('child-${child.id}'),
              onTap: onTap,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  children: [
                    AvatarBadge(avatar: child.avatar, size: 88),
                    const SizedBox(height: 12),
                    Text(
                      child.name,
                      textAlign: TextAlign.center,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: theme.textTheme.titleLarge,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      l10n.ageBandLabel(child.ageBand),
                      style: theme.textTheme.bodyMedium,
                    ),
                  ],
                ),
              ),
            ),
            if (onProgress != null)
              TextButton(
                key: Key('view-progress-${child.id}'),
                onPressed: onProgress,
                child: Text(l10n.viewProgress, textAlign: TextAlign.center),
              ),
          ],
        ),
      ),
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:uuid/uuid.dart';

import '../api/api_client.dart';
import '../api/models.dart';
import '../config.dart';
import '../l10n/gen/app_localizations.dart';
import '../onboarding/onboarding_store.dart';
import '../services.dart';

class PrivacyLink extends StatelessWidget {
  const PrivacyLink({super.key});

  @override
  Widget build(BuildContext context) => ListTile(
    key: const Key('privacy-link'),
    leading: const Icon(Icons.privacy_tip_outlined),
    title: Text(AppLocalizations.of(context).privacyTitle),
    trailing: const Icon(Icons.chevron_right),
    onTap: () => Navigator.push<void>(
      context,
      MaterialPageRoute(builder: (_) => const PrivacyScreen()),
    ),
  );
}

class PrivacyScreen extends StatefulWidget {
  const PrivacyScreen({super.key});
  @override
  State<PrivacyScreen> createState() => _PrivacyScreenState();
}

class _PrivacyScreenState extends State<PrivacyScreen> {
  final _code = TextEditingController();
  List<DeletionStatus> _history = [];
  List<ChildSummary> _children = [];
  List<ChildSummary>? _selected;
  bool _busy = false,
      _confirmed = false,
      _account = false,
      _sent = false,
      _ready = false;
  String? _error, _devCode, _owner;
  String _key = '';

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _run(_load);
    });
  }

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _run(Future<void> Function(Services) fn) async {
    if (_busy) return;
    final s = ServicesScope.of(context);
    final l = AppLocalizations.of(context);
    final user = s.auth.user;
    _owner ??= user?.id;
    if (user == null ||
        user.id != _owner ||
        user.role != 'guardian' ||
        s.children.playing != null) {
      setState(() => _error = l.privacyError);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await fn(s);
    } on ApiException catch (e) {
      if (mounted) {
        setState(
          () => _error = e.statusCode == 403
              ? l.privacyCodeError
              : l.privacyError,
        );
      }
    } on Object {
      if (mounted) setState(() => _error = l.privacyError);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _load(Services s) async {
    final receipt = await s.onboardingStore.read(OnboardingStore.receiptKey);
    if (_account && receipt == _key && await s.api.accountDeleted(_key)) {
      await s.auth.signOut();
      if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
      return;
    }
    final history = await s.api.deletionHistory();
    final children = await s.api.myChildren();
    if (!mounted || _owner != s.auth.user?.id) return;
    final ids = history.expand((r) => r.childIds).toSet();
    await s.queue?.forgetChildren(ids);
    await s.onboardingStore.clearPlay(ids);
    if (history.any((r) => r.account)) await s.onboardingStore.clearAll();
    if (s.children.children.any((c) => ids.contains(c.id))) {
      await s.children.refresh();
    }
    _history = history;
    _children = children.where((c) => !ids.contains(c.id)).toList();
    _ready = true;
    _selected = null;
    _code.clear();
  }

  void _select(List<ChildSummary> children, bool account) {
    setState(() {
      _account = account;
      _key = const Uuid().v4();
      _selected = children;
      _sent = false;
      _confirmed = false;
      _error = null;
      _devCode = null;
      _code.clear();
    });
  }

  Future<void> _submit(Services s) async {
    final ids = _selected!.map((c) => c.id).toList();
    if (_account) {
      await s.onboardingStore.write(OnboardingStore.receiptKey, _key);
    }
    final row = await s.api.requestDeletion(
      key: _key,
      code: _code.text,
      account: _account,
      childIds: ids,
    );
    _code.clear();
    _selected = null;
    _ready = false;
    _history = [row, ..._history];
    await s.queue?.forgetChildren(ids.toSet());
    await s.onboardingStore.clearPlay(ids.toSet());
    if (_account) await s.onboardingStore.clearAll();
    await s.children.refresh();
    await _load(s);
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final selected = _selected;
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(l.privacyTitle)),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 620),
            child: ListView(
              padding: const EdgeInsets.all(20),
              children: [
                if (_busy) const LinearProgressIndicator(),
                if (_error != null)
                  Text(
                    _error!,
                    style: TextStyle(color: theme.colorScheme.error),
                  ),
                if (selected != null) ...[
                  Text(
                    _account ? l.privacyAccount : l.privacyChild,
                    style: theme.textTheme.titleLarge,
                  ),
                  const SizedBox(height: 12),
                  Text(l.privacyHelp),
                  if (_account) Text(l.privacyAccountHelp),
                  for (final child in selected)
                    ListTile(
                      leading: const Icon(Icons.person_outline),
                      title: Text(child.name),
                      subtitle: Text(child.dateOfBirth),
                    ),
                  CheckboxListTile(
                    key: const Key('privacy-confirm'),
                    value: _confirmed,
                    title: Text(l.privacyConfirm),
                    onChanged: _busy
                        ? null
                        : (v) => setState(() => _confirmed = v == true),
                  ),
                  OutlinedButton(
                    onPressed: !_confirmed || _busy
                        ? null
                        : () => _run((s) async {
                            final result = await s.auth.requestCode(
                              s.auth.user!.phone,
                            );
                            _sent = result.sent;
                            _devCode = result.devCode;
                            _code.clear();
                          }),
                    child: Text(l.loginSendCode),
                  ),
                  if (_sent) ...[
                    if (AppConfig.showDevCode && _devCode != null)
                      Text(_devCode!),
                    TextField(
                      key: const Key('privacy-code'),
                      controller: _code,
                      enabled: !_busy,
                      decoration: InputDecoration(labelText: l.privacyCode),
                      textDirection: TextDirection.ltr,
                      keyboardType: TextInputType.number,
                      obscureText: true,
                      maxLength: 6,
                      inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                      onChanged: (_) => setState(() {}),
                    ),
                    FilledButton(
                      key: const Key('privacy-submit'),
                      style: FilledButton.styleFrom(
                        backgroundColor: theme.colorScheme.error,
                      ),
                      onPressed: _busy || !_confirmed || _code.text.length != 6
                          ? null
                          : () => _run(_submit),
                      child: Text(l.privacySubmit),
                    ),
                  ],
                  TextButton(
                    onPressed: _busy
                        ? null
                        : () => setState(() {
                            _selected = null;
                            _code.clear();
                          }),
                    child: Text(l.privacyBack),
                  ),
                ] else ...[
                  if (_history.isNotEmpty)
                    Text(l.privacyHistory, style: theme.textTheme.titleLarge),
                  for (final row in _history)
                    Card(
                      child: ListTile(
                        title: Text(
                          '${row.account ? l.privacyAccount : l.privacyChild} · ${row.id.substring(0, 8)}',
                        ),
                        subtitle: Text(switch (row.status) {
                          'completed' => l.privacyDone,
                          'processing' => l.privacyProcessing,
                          'failed' => l.privacyFailed,
                          _ => l.privacyPending,
                        }),
                      ),
                    ),
                  if (_ready && !_history.any((r) => r.account)) ...[
                    if (_children.isNotEmpty)
                      Text(l.privacyChild, style: theme.textTheme.titleMedium),
                    for (final child in _children)
                      ListTile(
                        key: Key('privacy-${child.id}'),
                        title: Text(child.name),
                        subtitle: Text(child.dateOfBirth),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: _busy ? null : () => _select([child], false),
                      ),
                    if (!_history.any((r) => r.status != 'completed'))
                      OutlinedButton.icon(
                        key: const Key('privacy-account'),
                        onPressed: _busy
                            ? null
                            : () => _select(_children, true),
                        icon: const Icon(Icons.person_remove_outlined),
                        label: Text(l.privacyAccount),
                      ),
                  ],
                ],
                if (selected == null || _error != null)
                  TextButton.icon(
                    onPressed: _busy ? null : () => _run(_load),
                    icon: const Icon(Icons.refresh),
                    label: Text(l.privacyRefresh),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class DeletionReceipt extends StatelessWidget {
  const DeletionReceipt({super.key});

  @override
  Widget build(BuildContext context) {
    final s = ServicesScope.of(context);
    final l = AppLocalizations.of(context);
    return FutureBuilder<String?>(
      future: s.onboardingStore.read(OnboardingStore.receiptKey),
      builder: (context, snapshot) {
        final key = snapshot.data;
        if (key == null) return const SizedBox.shrink();
        return TextButton(
          onPressed: () async {
            String message;
            try {
              message = await s.api.accountDeleted(key)
                  ? l.privacyDone
                  : l.privacyNotConfirmed;
            } on ApiException {
              message = l.privacyError;
            }
            if (context.mounted) {
              ScaffoldMessenger.of(context)
                  .showSnackBar(SnackBar(content: Text(message)));
            }
          },
          child: Text(l.privacyRefresh),
        );
      },
    );
  }
}

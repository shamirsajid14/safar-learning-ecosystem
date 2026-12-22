import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../auth/phone.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'admin_widgets.dart';

Future<void> showGuardianUnlock(BuildContext context) async {
  final done = await showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (_) => const _UnlockDialog(),
  );
  if (done == true && context.mounted) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(AppLocalizations.of(context).adminUnlockDone)),
    );
  }
}

class _UnlockDialog extends StatefulWidget {
  const _UnlockDialog();

  @override
  State<_UnlockDialog> createState() => _UnlockDialogState();
}

class _UnlockDialogState extends State<_UnlockDialog> {
  final _phone = TextEditingController();
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _phone.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_busy) return;
    final l10n = AppLocalizations.of(context);
    final phone = normalizePakistaniMobile(_phone.text);
    if (phone == null) {
      setState(() => _error = l10n.adminStaffPhoneRequired);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await ServicesScope.of(context).api.unlockGuardianOtp(phone);
      if (mounted) Navigator.pop(context, true);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        _busy = false;
        _error = e.statusCode == 409
            ? l10n.adminUnlockUnavailable
            : adminError(l10n, e);
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return PopScope(
      canPop: !_busy,
      child: AlertDialog(
        scrollable: true,
        title: Text(l10n.adminUnlock),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(l10n.adminUnlockHelp),
            const SizedBox(height: 16),
            TextField(
              key: const Key('unlock-phone'),
              enabled: !_busy,
              controller: _phone,
              keyboardType: TextInputType.phone,
              textDirection: TextDirection.ltr,
              decoration: InputDecoration(
                labelText: l10n.adminStaffPhoneHint,
                errorText: _error,
                errorMaxLines: 4,
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: _busy ? null : () => Navigator.pop(context),
            child: Text(l10n.dashboardCancel),
          ),
          FilledButton(
            key: const Key('confirm-otp-unlock'),
            onPressed: _busy ? null : _submit,
            child: Text(l10n.adminUnlockConfirm),
          ),
        ],
      ),
    );
  }
}

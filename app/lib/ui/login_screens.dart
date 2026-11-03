import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../api/api_client.dart';
import '../auth/phone.dart';
import '../config.dart';
import '../l10n/gen/app_localizations.dart';
import '../services.dart';
import 'common.dart';

/// Phone OTP sign-in: phone number → code. One question per screen.
class LoginFlow extends StatefulWidget {
  const LoginFlow({super.key});

  @override
  State<LoginFlow> createState() => _LoginFlowState();
}

class _LoginFlowState extends State<LoginFlow> {
  String? _phone;
  String? _devCode;

  @override
  Widget build(BuildContext context) {
    final phone = _phone;
    if (phone == null) {
      return PhoneScreen(
        onCodeSent: (phone, devCode) => setState(() {
          _phone = phone;
          _devCode = devCode;
        }),
      );
    }
    return CodeScreen(
      phone: phone,
      devCode: _devCode,
      onChangeNumber: () => setState(() {
        _phone = null;
        _devCode = null;
      }),
    );
  }
}

class PhoneScreen extends StatefulWidget {
  const PhoneScreen({super.key, required this.onCodeSent});

  /// [phone] is normalised (+923…); [devCode] is non-null only from a development
  /// server.
  final void Function(String phone, String? devCode) onCodeSent;

  @override
  State<PhoneScreen> createState() => _PhoneScreenState();
}

class _PhoneScreenState extends State<PhoneScreen> {
  final _controller = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final l10n = AppLocalizations.of(context);
    final phone = normalizePakistaniMobile(_controller.text);
    if (phone == null) {
      setState(() => _error = l10n.loginPhoneInvalid);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final result = await ServicesScope.of(context).auth.requestCode(phone);
      widget.onCodeSent(phone, result.devCode);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(
        () => _error = e.kind == ApiErrorKind.validation
            ? l10n.loginPhoneInvalid
            : apiErrorMessage(l10n, e),
      );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.loginTitle),
        actions: const [LanguageSwitch(), SizedBox(width: 8)],
      ),
      body: PageBody(
        children: [
          Text(
            l10n.loginPhonePrompt,
            style: Theme.of(context).textTheme.headlineMedium,
          ),
          const SizedBox(height: 24),
          TextField(
            key: const Key('phone-field'),
            controller: _controller,
            keyboardType: TextInputType.phone,
            // Digits read left-to-right in Urdu too.
            textDirection: TextDirection.ltr,
            inputFormatters: [
              FilteringTextInputFormatter.allow(RegExp(r'[0-9+ \-]')),
            ],
            style: const TextStyle(fontSize: 28, letterSpacing: 2),
            decoration: InputDecoration(
              border: const OutlineInputBorder(),
              hintText: '0300 1234567',
              hintTextDirection: TextDirection.ltr,
              errorText: _error,
              errorMaxLines: 3,
            ),
            onSubmitted: (_) => _submit(),
          ),
          const SizedBox(height: 32),
          BigButton(
            key: const Key('send-code'),
            label: l10n.loginSendCode,
            busy: _busy,
            onPressed: _submit,
          ),
        ],
      ),
    );
  }
}

class CodeScreen extends StatefulWidget {
  const CodeScreen({
    super.key,
    required this.phone,
    required this.onChangeNumber,
    this.devCode,
  });

  final String phone;
  final String? devCode;
  final VoidCallback onChangeNumber;

  @override
  State<CodeScreen> createState() => _CodeScreenState();
}

class _CodeScreenState extends State<CodeScreen> {
  final _controller = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final l10n = AppLocalizations.of(context);
    final code = _controller.text.trim();
    if (!RegExp(r'^\d{6}$').hasMatch(code)) {
      setState(() => _error = l10n.loginCodeInvalid);
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      // On success the app swaps this screen for home (AuthController notifies).
      await ServicesScope.of(context).auth.verifyCode(widget.phone, code);
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(
        () => _error = switch (e.kind) {
          ApiErrorKind.unauthorized ||
          ApiErrorKind.validation => l10n.loginWrongCode,
          _ => apiErrorMessage(l10n, e),
        },
      );
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final devCode = widget.devCode;
    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.loginTitle),
        actions: const [LanguageSwitch(), SizedBox(width: 8)],
      ),
      body: PageBody(
        children: [
          Text(
            l10n.loginCodePrompt(ltrIsolate(widget.phone)),
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 24),
          TextField(
            key: const Key('code-field'),
            controller: _controller,
            keyboardType: TextInputType.number,
            textDirection: TextDirection.ltr,
            textAlign: TextAlign.center,
            maxLength: 6,
            inputFormatters: [FilteringTextInputFormatter.digitsOnly],
            style: const TextStyle(fontSize: 36, letterSpacing: 12),
            decoration: InputDecoration(
              border: const OutlineInputBorder(),
              counterText: '',
              errorText: _error,
              errorMaxLines: 3,
            ),
            onSubmitted: (_) => _submit(),
          ),
          if (AppConfig.showDevCode && devCode != null) ...[
            const SizedBox(height: 12),
            Text(
              l10n.loginDevCode(ltrIsolate(devCode)),
              key: const Key('dev-code'),
              textAlign: TextAlign.center,
              style: TextStyle(color: Theme.of(context).colorScheme.tertiary),
            ),
          ],
          const SizedBox(height: 32),
          BigButton(
            key: const Key('verify-code'),
            label: l10n.loginVerify,
            busy: _busy,
            onPressed: _submit,
          ),
          const SizedBox(height: 16),
          TextButton(
            key: const Key('change-number'),
            style: TextButton.styleFrom(minimumSize: const Size.fromHeight(56)),
            onPressed: _busy ? null : widget.onChangeNumber,
            child: Text(
              l10n.loginChangeNumber,
              style: const TextStyle(fontSize: 20),
            ),
          ),
        ],
      ),
    );
  }
}

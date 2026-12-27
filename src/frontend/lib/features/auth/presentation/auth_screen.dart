import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';

import '../../../core/widgets/auth_widgets.dart';
import '../../../core/widgets/connection_switcher.dart';
import '../../../l10n/app_localizations.dart';
import '../../settings/presentation/preferences.dart';
import '../application/auth_controller.dart';

String authErrorText(AppLocalizations text, AuthError error) => switch (error) {
  AuthError.credentials => text.invalidCredentials,
  AuthError.emailExists => text.emailExists,
  AuthError.validation => text.authValidation,
  AuthError.connection => text.authConnection,
  AuthError.storage => text.authStorage,
  AuthError.registered => text.accountCreated,
  AuthError.unknown => text.authUnknown,
};

class AuthScreen extends ConsumerStatefulWidget {
  const AuthScreen({super.key, this.register = false});
  final bool register;
  @override
  ConsumerState<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends ConsumerState<AuthScreen> {
  final _form = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _confirmation = TextEditingController();
  bool _visible = false;
  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _password.dispose();
    _confirmation.dispose();
    super.dispose();
  }

  void _submit() {
    final auth = ref.read(authControllerProvider);
    if (auth.busy || !_form.currentState!.validate()) return;
    auth.submit(
      email: _email.text,
      password: _password.text,
      name: widget.register ? _name.text : null,
      language: ref.read(preferencesProvider).locale.languageCode,
    );
  }

  @override
  Widget build(BuildContext context) {
    final text = AppLocalizations.of(context)!;
    final auth = ref.watch(authControllerProvider);
    final locale = ref.watch(preferencesProvider).locale.languageCode;
    return ListenableBuilder(
      listenable: auth,
      builder: (context, _) => Scaffold(
        appBar: AppBar(
          title: const Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.water_drop_outlined),
              SizedBox(width: 8),
              Flexible(child: Text('DalaSu', overflow: TextOverflow.ellipsis)),
            ],
          ),
          actions: [
            Padding(
              padding: const EdgeInsets.only(right: 16),
              child: DropdownButton<String>(
                value: locale,
                underline: const SizedBox.shrink(),
                items: const [
                  DropdownMenuItem(value: 'ru', child: Text('Русский')),
                  DropdownMenuItem(value: 'kk', child: Text('Қазақша')),
                ],
                onChanged: (value) {
                  if (value != null) {
                    ref.read(preferencesProvider.notifier).setLanguage(value);
                  }
                },
              ),
            ),
          ],
        ),
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(16),
                child: AutofillGroup(
                  child: Form(
                    key: _form,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          widget.register
                              ? text.registerTitle
                              : text.loginTitle,
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                        const SizedBox(height: 8),
                        Text(text.authSubtitle),
                        const SizedBox(height: 24),
                        AppCard(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              if (widget.register)
                                AppTextField(
                                  label: text.displayName,
                                  controller: _name,
                                  enabled: !auth.busy,
                                  autofillHints: const [AutofillHints.name],
                                  validator: (v) =>
                                      v == null ||
                                          v.trim().isEmpty ||
                                          v.trim().runes.length > 100
                                      ? text.invalidName
                                      : null,
                                ),
                              AppTextField(
                                label: text.email,
                                controller: _email,
                                enabled: !auth.busy,
                                keyboardType: TextInputType.emailAddress,
                                autofillHints: const [AutofillHints.email],
                                validator: (v) =>
                                    v == null ||
                                        !RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
                                            .hasMatch(v.trim())
                                    ? text.invalidEmail
                                    : null,
                              ),
                              AppTextField(
                                label: text.password,
                                controller: _password,
                                enabled: !auth.busy,
                                obscure: !_visible,
                                hint: widget.register
                                    ? text.passwordHint
                                    : null,
                                autofillHints: [
                                  widget.register
                                      ? AutofillHints.newPassword
                                      : AutofillHints.password,
                                ],
                                suffix: IconButton(
                                  tooltip: _visible
                                      ? text.hidePassword
                                      : text.showPassword,
                                  onPressed: () =>
                                      setState(() => _visible = !_visible),
                                  icon: Icon(
                                    _visible
                                        ? Icons.visibility_off_outlined
                                        : Icons.visibility_outlined,
                                  ),
                                ),
                                onSubmitted: widget.register ? null : _submit,
                                validator: (v) {
                                  final length = v?.runes.length ?? 0;
                                  if (length == 0) return text.requiredField;
                                  return length > 128 ||
                                          (widget.register && length < 12)
                                      ? text.passwordHint
                                      : null;
                                },
                              ),
                              if (widget.register)
                                AppTextField(
                                  label: text.confirmPassword,
                                  controller: _confirmation,
                                  enabled: !auth.busy,
                                  obscure: !_visible,
                                  onSubmitted: _submit,
                                  validator: (v) => v != _password.text
                                      ? text.passwordMismatch
                                      : null,
                                ),
                              if (auth.error != null)
                                Padding(
                                  padding: const EdgeInsets.only(bottom: 16),
                                  child: Semantics(
                                    liveRegion: true,
                                    child: Text(
                                      authErrorText(text, auth.error!),
                                      style: TextStyle(
                                        color: Theme.of(context)
                                            .colorScheme
                                            .error,
                                      ),
                                    ),
                                  ),
                                ),
                              PrimaryButton(
                                label: widget.register
                                    ? text.register
                                    : text.login,
                                loading: auth.busy,
                                onPressed: _submit,
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(height: 12),
                        TextButton(
                          onPressed: auth.busy
                              ? null
                              : () => context.go(
                                  widget.register ? '/login' : '/register',
                                ),
                          child: Text(
                            widget.register ? text.haveAccount : text.noAccount,
                          ),
                        ),
                        const SizedBox(height: 16),
                        const ConnectionSwitcher(),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class SessionScreen extends ConsumerWidget {
  const SessionScreen({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final auth = ref.watch(authControllerProvider);
    final text = AppLocalizations.of(context)!;
    return ListenableBuilder(
      listenable: auth,
      builder: (context, _) => Scaffold(
        body: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (auth.busy || auth.status == AuthStatus.restoring) ...[
                    const CircularProgressIndicator(),
                    const SizedBox(height: 16),
                    Text(text.checkingSession),
                  ] else ...[
                    Text(authErrorText(text, auth.error ?? AuthError.unknown)),
                    const SizedBox(height: 16),
                    if (auth.canRetry)
                      FilledButton(
                        onPressed: auth.restore,
                        child: Text(text.retry),
                      ),
                    if (auth.canLogout)
                      OutlinedButton(
                        onPressed: auth.logout,
                        child: Text(text.logout),
                      ),
                  ],
                  const SizedBox(height: 16),
                  const ConnectionSwitcher(),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

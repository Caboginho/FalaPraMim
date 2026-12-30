import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/features/auth/google_identity_button.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  bool _registering = false;
  bool _isSubmitting = false;
  String? _error;

  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() {
      _isSubmitting = true;
      _error = null;
    });
    try {
      final state = context.read<AppState>();
      if (_registering) {
        await state.register(
          name: _name.text.trim(),
          email: _email.text.trim(),
          password: _password.text,
        );
      } else {
        await state.login(_email.text.trim(), _password.text);
      }
      if (mounted) Navigator.of(context).pop();
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } catch (_) {
      if (mounted) setState(() => _error = 'Não foi possível conectar à API.');
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(_registering ? 'Criar conta' : 'Entrar')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'FalaPraMim!',
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 16),
              if (_registering) ...[
                TextFormField(
                  controller: _name,
                  decoration: const InputDecoration(labelText: 'Nome'),
                  validator: (value) => value == null || value.trim().length < 2
                      ? 'Informe seu nome.'
                      : null,
                ),
                const SizedBox(height: 12),
              ],
              TextFormField(
                controller: _email,
                keyboardType: TextInputType.emailAddress,
                decoration: const InputDecoration(labelText: 'E-mail'),
                validator: (value) => value == null || !value.contains('@')
                    ? 'Informe um e-mail válido.'
                    : null,
              ),
              const SizedBox(height: 12),
              TextFormField(
                controller: _password,
                obscureText: true,
                decoration: const InputDecoration(labelText: 'Senha'),
                validator: (value) =>
                    value == null ||
                        (_registering ? value.length < 8 : value.isEmpty)
                    ? (_registering
                          ? 'Use pelo menos 8 caracteres.'
                          : 'Informe sua senha.')
                    : null,
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                Text(
                  _error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              ],
              const SizedBox(height: 20),
              PrimaryButton(
                onPressed: _isSubmitting ? null : _submit,
                label: _isSubmitting
                    ? 'Aguarde...'
                    : (_registering ? 'Criar conta' : 'Entrar'),
              ),
              TextButton(
                onPressed: _isSubmitting
                    ? null
                    : () => setState(() {
                        _registering = !_registering;
                        _error = null;
                      }),
                child: Text(
                  _registering
                      ? 'Já tenho conta: entrar'
                      : 'Ainda não tenho conta: cadastrar',
                ),
              ),
              const SizedBox(height: 8),
              const Text('Ou use uma forma de acesso alternativa'),
              const SizedBox(height: 8),
              GoogleIdentityButton(
                label: 'Continuar com Google',
                enabled: !_isSubmitting,
                onIdToken: _completeGoogleLogin,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _completeGoogleLogin(String idToken) async {
    setState(() {
      _isSubmitting = true;
      _error = null;
    });
    try {
      await context.read<AppState>().loginWithGoogle(idToken);
      if (mounted) Navigator.of(context).pop();
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } catch (_) {
      if (mounted) {
        setState(() => _error = 'Não foi possível entrar com Google.');
      }
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }
}

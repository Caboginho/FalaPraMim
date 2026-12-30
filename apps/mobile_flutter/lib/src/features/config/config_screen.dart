import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/config/admin_profile_dialog.dart';
import 'package:falapramim/src/features/auth/login_screen.dart';
import 'package:falapramim/src/features/auth/google_identity_button.dart';
import 'package:falapramim/src/models/admin_profile.dart';
import 'package:falapramim/src/models/business.dart';

class ConfigScreen extends StatefulWidget {
  const ConfigScreen({super.key});

  @override
  State<ConfigScreen> createState() => _ConfigScreenState();
}

class _ConfigScreenState extends State<ConfigScreen> {
  bool _isSubmitting = false;

  @override
  void dispose() {
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // Configuracoes de login e perfil vendedor.
    final state = context.watch<AppState>();
    return Padding(
      padding: const EdgeInsets.all(16),
      child: ListView(
        children: [
          const Text(
            'Configuracoes',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 16),
          _buildLoginCard(state),
          const SizedBox(height: 16),
          if (state.isLoggedIn) ...[
            _buildBusinessesCard(state),
            const SizedBox(height: 16),
          ],
          if (state.isAdmin)
            _buildAdminCard(state),
        ],
      ),
    );
  }

  Widget _buildBusinessesCard(AppState state) {
    final active = state.businesses.where((item) => item.isActive).toList();
    final invitations = state.businesses
        .where((item) => item.membershipStatus == 'invited')
        .toList();
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Meu perfil de negócio',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            const Text(
              'Use esta mesma conta para comprar como cliente e, se quiser, '
              'publicar produtos ou serviços. Criar um negócio não remove '
              'seu acesso ao catálogo nem aos seus pedidos.',
            ),
            const SizedBox(height: 8),
            if (active.isNotEmpty)
              DropdownButtonFormField<String>(
                key: ValueKey(state.activeBusinessId),
                initialValue: state.activeBusinessId,
                decoration: const InputDecoration(labelText: 'Negócio ativo'),
                items: [
                  for (final business in active)
                    DropdownMenuItem(
                      value: business.id,
                      child: Text(
                        '${business.publicName} · ${business.memberRole}',
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                ],
                onChanged: _isSubmitting
                    ? null
                    : (value) => state.selectBusiness(value),
              )
            else
              const Text(
                'Crie seu negócio para oferecer produtos ou serviços, ou aceite um convite de equipe.',
              ),
            for (final invite in invitations)
              ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(invite.publicName),
                subtitle: Text('Convite para ${invite.memberRole}'),
                trailing: TextButton(
                  onPressed: _isSubmitting
                      ? null
                      : () => _acceptInvitation(state, invite),
                  child: const Text('Aceitar'),
                ),
              ),
            const SizedBox(height: 8),
            OutlinedButton.icon(
              onPressed: _isSubmitting ? null : () => _createBusiness(state),
              icon: const Icon(Icons.add_business),
              label: const Text('Oferecer produtos ou serviços'),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildLoginCard(AppState state) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              state.isLoggedIn ? 'Perfil' : 'Entrar',
              style: const TextStyle(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 12),
            if (state.isLoggedIn)
              Text(
                state.email ?? '',
                style: const TextStyle(color: Color(0xFF616161)),
              ),
            const SizedBox(height: 12),
            Row(
              children: [
                PrimaryButton(
                  onPressed: _isSubmitting
                      ? null
                      : () {
                          if (state.isLoggedIn) {
                            _handleRefresh(state);
                          } else {
                            Navigator.of(context).push<void>(
                              MaterialPageRoute<void>(
                                builder: (_) => const LoginScreen(),
                              ),
                            );
                          }
                        },
                  fullWidth: false,
                  child: Text(
                    state.isLoggedIn
                        ? 'Atualizar perfil'
                        : 'Entrar ou criar conta',
                  ),
                ),
                const SizedBox(width: 12),
                if (state.isLoggedIn)
                  SecondaryButton(
                    onPressed: _isSubmitting
                        ? null
                        : () => _handleLogout(state),
                    fullWidth: false,
                    child: const Text('Sair'),
                  ),
              ],
            ),
            if (state.isLoggedIn) ...[
              const SizedBox(height: 12),
              GoogleIdentityButton(
                label: 'Vincular Google a esta conta',
                enabled: !_isSubmitting,
                onIdToken: _linkGoogleAccount,
              ),
              const SizedBox(height: 4),
              const Text(
                'Depois de vincular, você poderá entrar com senha ou Google na mesma conta.',
                style: TextStyle(color: Color(0xFF757575)),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildAdminCard(AppState state) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Cadastro administrativo legado',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            Text(
              state.isAdmin
                  ? 'Este cadastro é usado por funções administrativas antigas; negócios e ofertas são gerenciados na área de negócio.'
                  : 'Este cadastro antigo não é necessário para criar um negócio ou publicar ofertas.',
              style: const TextStyle(color: Color(0xFF757575)),
            ),
            const SizedBox(height: 12),
            PrimaryButton(
              onPressed: state.isLoggedIn && !_isSubmitting
                  ? () => _upgradeAdmin(state)
                  : null,
              icon: Icons.admin_panel_settings,
              label: state.isAdmin
                  ? 'Editar cadastro legado'
                  : 'Abrir cadastro legado',
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _createBusiness(AppState state) async {
    final controllers = <String, TextEditingController>{
      'name': TextEditingController(),
      'legal': TextEditingController(),
    };
    final result = await showDialog<Map<String, String>>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Novo negócio'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(
              controller: controllers['name'],
              autofocus: true,
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(labelText: 'Nome público'),
            ),
            TextField(
              controller: controllers['legal'],
              textCapitalization: TextCapitalization.words,
              decoration: const InputDecoration(
                labelText: 'Razão social (opcional)',
              ),
            ),
            const SizedBox(height: 8),
            const Align(
              alignment: Alignment.centerLeft,
              child: Text('Moeda inicial: BRL · Fuso: America/Bahia'),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () {
              final name = controllers['name']!.text.trim();
              if (name.length < 2) return;
              Navigator.pop(dialogContext, {
                'name': name,
                'legal': controllers['legal']!.text.trim(),
              });
            },
            child: const Text('Criar'),
          ),
        ],
      ),
    );
    for (final controller in controllers.values) {
      controller.dispose();
    }
    if (result == null) return;

    setState(() => _isSubmitting = true);
    try {
      await state.createBusiness(
        publicName: result['name']!,
        legalName: result['legal']!.isEmpty ? null : result['legal'],
      );
      _showMessage('Negócio criado.');
    } on ApiException catch (error) {
      _showMessage(error.message);
    } catch (_) {
      _showMessage('Não foi possível criar o negócio.');
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  Future<void> _acceptInvitation(AppState state, Business invitation) async {
    setState(() => _isSubmitting = true);
    try {
      await state.acceptBusinessInvitation(invitation);
      _showMessage('Convite aceito.');
    } on ApiException catch (error) {
      _showMessage(error.message);
    } catch (_) {
      _showMessage('Não foi possível aceitar o convite.');
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  Future<void> _handleRefresh(AppState state) async {
    setState(() => _isSubmitting = true);
    await state.refreshProfile();
    if (mounted) setState(() => _isSubmitting = false);
  }

  Future<void> _handleLogout(AppState state) async {
    setState(() => _isSubmitting = true);
    await state.logout();
    if (mounted) {
      setState(() => _isSubmitting = false);
    }
  }

  Future<void> _linkGoogleAccount(String idToken) async {
    setState(() => _isSubmitting = true);
    try {
      await context.read<AppState>().linkGoogleAccount(idToken);
      _showMessage(
        'Google vinculado à sua conta. Você continua com o mesmo perfil.',
      );
    } on ApiException catch (error) {
      _showMessage(error.message);
    } catch (_) {
      _showMessage('Não foi possível vincular a conta Google.');
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  Future<void> _upgradeAdmin(AppState state) async {
    final payload = await _openAdminProfileDialog(state);
    if (payload == null) {
      return;
    }
    setState(() => _isSubmitting = true);
    try {
      await state.upgradeToAdmin(payload);
      _showMessage('Perfil admin ativado.');
    } on ApiException catch (error) {
      _showMessage(error.message);
    } catch (_) {
      _showMessage('Erro ao ativar admin.');
    } finally {
      if (mounted) {
        setState(() => _isSubmitting = false);
      }
    }
  }

  Future<Map<String, dynamic>?> _openAdminProfileDialog(AppState state) async {
    AdminProfile? profile;
    try {
      profile = await state.userRepository.getAdminProfile();
    } catch (_) {
      profile = null;
    }
    if (!mounted) return null;
    return openAdminProfileDialog(context, initial: profile);
  }

  void _showMessage(String message) {
    showMessage(context, message);
  }
}

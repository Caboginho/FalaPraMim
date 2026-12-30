import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/business.dart';

class BusinessTeamScreen extends StatefulWidget {
  const BusinessTeamScreen({super.key});

  @override
  State<BusinessTeamScreen> createState() => _BusinessTeamScreenState();
}

class _BusinessTeamScreenState extends State<BusinessTeamScreen> {
  Future<List<BusinessMember>>? _membersFuture;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _membersFuture ??= _loadMembers();
  }

  Future<List<BusinessMember>> _loadMembers() {
    final state = context.read<AppState>();
    final business = state.activeBusiness;
    if (business == null) return Future.value(const []);
    return state.businessRepository.listMembers(business.id);
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final business = state.activeBusiness;
    if (business == null) {
      return const Center(child: Text('Selecione um negócio ativo.'));
    }
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              const Expanded(
                child: Text(
                  'Pessoas e funções do negócio',
                  style: TextStyle(fontWeight: FontWeight.bold),
                ),
              ),
              IconButton(
                tooltip: 'Atualizar equipe',
                onPressed: _refresh,
                icon: const Icon(Icons.refresh),
              ),
              FilledButton.icon(
                onPressed: () => _invite(state, business),
                icon: const Icon(Icons.person_add_alt_1),
                label: const Text('Convidar'),
              ),
            ],
          ),
        ),
        Expanded(
          child: FutureBuilder<List<BusinessMember>>(
            future: _membersFuture,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              if (snapshot.hasError) {
                final message = snapshot.error is ApiException
                    ? (snapshot.error! as ApiException).message
                    : 'Não foi possível carregar a equipe.';
                return Center(child: Text(message));
              }
              final members = snapshot.data ?? const <BusinessMember>[];
              if (members.isEmpty) {
                return const Center(
                  child: Text('Nenhuma associação cadastrada.'),
                );
              }
              return ListView.builder(
                itemCount: members.length,
                itemBuilder: (context, index) {
                  final member = members[index];
                  return ListTile(
                    leading: CircleAvatar(
                      child: Text(
                        (member.name ?? member.email)
                            .substring(0, 1)
                            .toUpperCase(),
                      ),
                    ),
                    title: Text(member.name ?? member.email),
                    subtitle: Text(member.email),
                    trailing: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          crossAxisAlignment: CrossAxisAlignment.end,
                          children: [
                            Text(_roleLabel(member.role)),
                            Text(_statusLabel(member.status)),
                          ],
                        ),
                        if (state.isBusinessManager &&
                            member.userId != state.userId)
                          PopupMenuButton<String>(
                            tooltip: 'Gerenciar pessoa',
                            onSelected: (action) =>
                                _manageMember(state, business, member, action),
                            itemBuilder: (context) => [
                              if (member.role != 'owner' ||
                                  business.memberRole == 'owner')
                                const PopupMenuItem(
                                  value: 'role',
                                  child: Text('Alterar funcao'),
                                ),
                              PopupMenuItem(
                                value: 'status',
                                child: Text(
                                  member.status == 'active'
                                      ? 'Suspender acesso'
                                      : member.status == 'invited'
                                      ? 'Cancelar convite'
                                      : 'Reativar acesso',
                                ),
                              ),
                            ],
                          ),
                      ],
                    ),
                  );
                },
              );
            },
          ),
        ),
      ],
    );
  }

  Future<void> _refresh() async {
    setState(() => _membersFuture = _loadMembers());
    await _membersFuture;
  }

  Future<void> _invite(AppState state, Business business) async {
    final email = TextEditingController();
    var role = 'worker';
    final values = await showDialog<Map<String, String>>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (context, setDialogState) => AlertDialog(
          title: const Text('Convidar pessoa'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: email,
                keyboardType: TextInputType.emailAddress,
                decoration: const InputDecoration(labelText: 'E-mail da conta'),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                initialValue: role,
                decoration: const InputDecoration(labelText: 'Função'),
                items: const [
                  DropdownMenuItem(value: 'manager', child: Text('Gestão')),
                  DropdownMenuItem(
                    value: 'worker',
                    child: Text('Prestador/equipe'),
                  ),
                  DropdownMenuItem(value: 'courier', child: Text('Entregador')),
                  DropdownMenuItem(value: 'finance', child: Text('Financeiro')),
                ],
                onChanged: (value) {
                  if (value != null) setDialogState(() => role = value);
                },
              ),
              const SizedBox(height: 8),
              const Text(
                'A pessoa precisa ter uma conta. Ela aceitará o convite ao entrar.',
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
                final value = email.text.trim();
                if (!value.contains('@')) return;
                Navigator.pop(dialogContext, {'email': value, 'role': role});
              },
              child: const Text('Enviar convite'),
            ),
          ],
        ),
      ),
    );
    email.dispose();
    if (values == null || !mounted) return;
    try {
      await state.businessRepository.invite(
        businessId: business.id,
        email: values['email']!,
        role: values['role']!,
      );
      await _refresh();
      if (mounted) showMessage(context, 'Convite registrado.');
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) {
        showMessage(context, 'Não foi possível registrar o convite.');
      }
    }
  }

  Future<void> _manageMember(
    AppState state,
    Business business,
    BusinessMember member,
    String action,
  ) async {
    String? role;
    String? status;
    if (action == 'role') {
      final roles = <String>['manager', 'worker', 'courier', 'finance'];
      if (business.memberRole == 'owner') roles.insert(0, 'owner');
      role = await showDialog<String>(
        context: context,
        builder: (dialogContext) => SimpleDialog(
          title: const Text('Alterar funcao'),
          children: [
            for (final option in roles)
              SimpleDialogOption(
                onPressed: () => Navigator.pop(dialogContext, option),
                child: Row(
                  children: [
                    Expanded(child: Text(_roleLabel(option))),
                    if (member.role == option) const Icon(Icons.check),
                  ],
                ),
              ),
          ],
        ),
      );
      if (role == null || role == member.role) return;
    } else {
      status = member.status == 'active' ? 'suspended' : 'active';
      if (member.status == 'active') {
        final confirmed = await showDialog<bool>(
          context: context,
          builder: (dialogContext) => AlertDialog(
            title: const Text('Suspender acesso?'),
            content: Text(
              '${member.name ?? member.email} perdera acesso ao negocio.',
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(dialogContext, false),
                child: const Text('Voltar'),
              ),
              FilledButton(
                onPressed: () => Navigator.pop(dialogContext, true),
                child: const Text('Suspender'),
              ),
            ],
          ),
        );
        if (confirmed != true) return;
      }
    }
    try {
      await state.businessRepository.updateMember(
        businessId: business.id,
        memberId: member.id,
        role: role,
        status: status,
      );
      await _refresh();
      if (mounted) showMessage(context, 'Equipe atualizada.');
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) showMessage(context, 'Nao foi possivel atualizar a equipe.');
    }
  }

  String _roleLabel(String role) => switch (role) {
    'owner' => 'Proprietário',
    'manager' => 'Gestão',
    'worker' => 'Prestador/equipe',
    'courier' => 'Entregador',
    'finance' => 'Financeiro',
    _ => role,
  };

  String _statusLabel(String status) => switch (status) {
    'active' => 'Ativo',
    'invited' => 'Convite pendente',
    'suspended' => 'Suspenso',
    _ => status,
  };
}

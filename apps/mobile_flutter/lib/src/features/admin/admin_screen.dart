import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/admin/admin_dashboard_screen.dart';
import 'package:falapramim/src/features/admin/admin_orders_screen.dart';
import 'package:falapramim/src/features/admin/admin_purchases_screen.dart';
import 'package:falapramim/src/features/admin/admin_products_screen.dart';
import 'package:falapramim/src/features/admin/admin_raw_materials_screen.dart';
import 'package:falapramim/src/features/admin/business_team_screen.dart';
import 'package:falapramim/src/features/admin/business_logistics_screen.dart';
import 'package:falapramim/src/features/admin/service_hours_screen.dart';
import 'package:falapramim/src/features/config/admin_profile_dialog.dart';
import 'package:falapramim/src/models/admin_profile.dart';

class AdminScreen extends StatefulWidget {
  const AdminScreen({super.key});

  @override
  State<AdminScreen> createState() => _AdminScreenState();
}

class _AdminScreenState extends State<AdminScreen> {
  Future<AdminProfile?>? _profileFuture;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _profileFuture ??= _loadProfile();
  }

  Future<AdminProfile?> _loadProfile() async {
    try {
      return await context.read<AppState>().userRepository.getAdminProfile();
    } catch (_) {
      return null;
    }
  }

  Future<void> _refreshProfile() async {
    setState(() {
      _profileFuture = _loadProfile();
    });
    await _profileFuture;
  }

  @override
  Widget build(BuildContext context) {
    // Abas principais do painel admin (dashboard, produtos e operacoes).
    final state = context.watch<AppState>();
    final title = state.businessName ?? 'Loja';
    final legacySeller = state.hasLegacySellerProfile;
    final tabs = legacySeller
        ? const <Widget>[
            Tab(text: 'Dashboard'),
            Tab(text: 'Produtos'),
            Tab(text: 'Pedidos'),
            Tab(text: 'Agenda'),
            Tab(text: 'Materiais'),
            Tab(text: 'Compras'),
            Tab(text: 'Entrega'),
          ]
        : const <Widget>[
            Tab(text: 'Produtos'),
            Tab(text: 'Pedidos'),
            Tab(text: 'Agenda'),
            Tab(text: 'Equipe'),
            Tab(text: 'Entrega'),
          ];
    final views = legacySeller
        ? const <Widget>[
            AdminDashboardScreen(),
            AdminProductsScreen(),
            AdminOrdersScreen(),
            ServiceHoursScreen(),
            AdminRawMaterialsScreen(),
            AdminPurchasesScreen(),
            BusinessLogisticsScreen(),
          ]
        : const <Widget>[
            AdminProductsScreen(),
            AdminOrdersScreen(),
            ServiceHoursScreen(),
            BusinessTeamScreen(),
            BusinessLogisticsScreen(),
          ];
    return DefaultTabController(
      length: tabs.length,
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                TertiaryButton(
                  onPressed: () => _sync(context),
                  icon: Icons.sync,
                  child: const Text('Sincronizar'),
                ),
              ],
            ),
          ),
          FutureBuilder<AdminProfile?>(
            future: _profileFuture,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const SizedBox.shrink();
              }
              if (snapshot.data != null || !legacySeller) {
                return const SizedBox.shrink();
              }
              return Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: Card(
                  color: const Color(0xFFFFF3CD),
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Row(
                      children: [
                        const Icon(Icons.storefront, color: Color(0xFF8A6D3B)),
                        const SizedBox(width: 12),
                        const Expanded(
                          child: Text(
                            'Complete o perfil vendedor para publicar produtos.',
                          ),
                        ),
                        TertiaryButton(
                          onPressed: _openProfile,
                          child: const Text('Cadastrar'),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            },
          ),
          TabBar(tabs: tabs, isScrollable: true),
          Expanded(child: TabBarView(children: views)),
        ],
      ),
    );
  }

  Future<void> _openProfile() async {
    final state = context.read<AppState>();
    if (!state.isLoggedIn) {
      _showMessage('Entre com seu email primeiro.');
      return;
    }
    final payload = await openAdminProfileDialog(context);
    if (payload == null) {
      return;
    }
    try {
      await state.upgradeToAdmin(payload);
      await _refreshProfile();
    } on ApiException catch (error) {
      _showMessage(error.message);
    } catch (_) {
      _showMessage('Erro ao salvar perfil vendedor.');
    }
  }

  void _showMessage(String message) => showMessage(context, message);
}

Future<void> _sync(BuildContext context) async {
  try {
    final status = await context.read<AppState>().syncRepository.getStatus();
    if (!context.mounted) return;
    final provider = status['provider'] ?? 'local';
    final state = status['status'] ?? 'ok';
    showMessage(context, 'Sincronizacao: $state ($provider)');
  } on ApiException catch (error) {
    if (!context.mounted) return;
    showMessage(context, error.message);
  } catch (_) {
    if (!context.mounted) return;
    showMessage(context, 'Falha ao sincronizar.');
  }
}

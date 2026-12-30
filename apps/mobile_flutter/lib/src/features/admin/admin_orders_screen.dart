import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/admin/admin_order_detail_screen.dart';
import 'package:falapramim/src/features/admin/seller_gate.dart';
import 'package:falapramim/src/models/order.dart';

class AdminOrdersScreen extends StatefulWidget {
  const AdminOrdersScreen({super.key});

  @override
  State<AdminOrdersScreen> createState() => _AdminOrdersScreenState();
}

class _AdminOrdersScreenState extends State<AdminOrdersScreen>
    with SellerGateMixin {
  Future<List<Order>>? _future;
  String? _statusFilter;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _loadOrders();
  }

  Future<List<Order>> _loadOrders() {
    return context.read<AppState>().orderRepository.getAllOrders(
      status: _statusFilter,
    );
  }

  Future<void> _refresh() async {
    setState(() {
      _future = _loadOrders();
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    // Lista de pedidos do vendedor com filtro de status.
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              const Text('Status:'),
              const SizedBox(width: 12),
              Expanded(
                child: AppDropdownField<String>(
                  value: _statusFilter,
                  items: const [
                    DropdownMenuItem(value: null, child: Text('Todos')),
                    DropdownMenuItem(value: 'CREATED', child: Text('CREATED')),
                    DropdownMenuItem(value: 'PAID', child: Text('PAID')),
                    DropdownMenuItem(
                      value: 'IN_PROGRESS',
                      child: Text('IN_PROGRESS'),
                    ),
                    DropdownMenuItem(value: 'READY', child: Text('READY')),
                    DropdownMenuItem(
                      value: 'DISPATCHED',
                      child: Text('DISPATCHED'),
                    ),
                    DropdownMenuItem(
                      value: 'COMPLETED',
                      child: Text('COMPLETED'),
                    ),
                    DropdownMenuItem(
                      value: 'CANCELED',
                      child: Text('CANCELED'),
                    ),
                  ],
                  onChanged: (value) {
                    setState(() {
                      _statusFilter = value;
                      _future = _loadOrders();
                    });
                  },
                ),
              ),
              IconButton(icon: const Icon(Icons.refresh), onPressed: _refresh),
            ],
          ),
        ),
        Expanded(
          child: FutureBuilder<List<Order>>(
            future: _future,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              if (snapshot.hasError) {
                final error = snapshot.error;
                if (error is ApiException &&
                    error.message.toLowerCase().contains('seller profile')) {
                  return SellerRequiredView(
                    message:
                        'Para gerenciar pedidos, complete o perfil vendedor.',
                    onPressed: _handleSellerCta,
                  );
                }
                final message = error is ApiException
                    ? error.message
                    : 'Erro ao carregar pedidos.';
                return Center(child: Text(message));
              }
              final orders = snapshot.data ?? [];
              if (orders.isEmpty) {
                return const Center(child: Text('Nenhum pedido encontrado.'));
              }
              return RefreshIndicator(
                onRefresh: _refresh,
                child: ListView.separated(
                  padding: const EdgeInsets.all(16),
                  itemBuilder: (context, index) {
                    final order = orders[index];
                    return Card(
                      child: ListTile(
                        title: Text('Pedido #${order.id.substring(0, 6)}'),
                        subtitle: Text(
                          'Status: ${order.status} - ${formatCurrency(order.totalCents, currency: order.currency)}',
                        ),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: () async {
                          await Navigator.of(context).push(
                            MaterialPageRoute(
                              builder: (_) =>
                                  AdminOrderDetailScreen(orderId: order.id),
                            ),
                          );
                          await _refresh();
                        },
                      ),
                    );
                  },
                  separatorBuilder: (_, __) => const SizedBox(height: 12),
                  itemCount: orders.length,
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Future<void> _handleSellerCta() async {
    final allowed = await ensureSellerProfile();
    if (allowed) {
      await _refresh();
    }
  }
}

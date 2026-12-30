import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/orders/order_detail_screen.dart';
import 'package:falapramim/src/models/order.dart';

class OrdersScreen extends StatefulWidget {
  const OrdersScreen({super.key});

  @override
  State<OrdersScreen> createState() => _OrdersScreenState();
}

class _OrdersScreenState extends State<OrdersScreen>
    with WidgetsBindingObserver {
  Future<List<Order>>? _future;
  int _lastOrdersVersion = 0;
  Timer? _autoRefreshTimer;
  bool _isRefreshing = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _autoRefreshTimer = Timer.periodic(
      const Duration(seconds: 30),
      (_) => _refreshIfIdle(),
    );
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final state = context.read<AppState>();
    if (state.isLoggedIn) {
      _lastOrdersVersion = state.ordersVersion;
      _future ??= _loadOrders();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _autoRefreshTimer?.cancel();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _refreshIfIdle();
    }
  }

  Future<List<Order>> _loadOrders() {
    return context.read<AppState>().orderRepository.getMyOrders();
  }

  Future<void> _refreshIfIdle() async {
    if (_isRefreshing || !mounted) {
      return;
    }
    await _refresh();
  }

  Future<void> _refresh() async {
    _isRefreshing = true;
    setState(() {
      _future = _loadOrders();
    });
    await _future;
    if (mounted) {
      _isRefreshing = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    // Lista os pedidos do cliente logado.
    final state = context.watch<AppState>();
    if (!state.isLoggedIn) {
      return const Center(child: Text('Faca login para ver seus pedidos.'));
    }
    if (state.ordersVersion != _lastOrdersVersion) {
      _lastOrdersVersion = state.ordersVersion;
      _future = _loadOrders();
    }
    return FutureBuilder<List<Order>>(
      future: _future,
      builder: (context, snapshot) {
        Widget scrollChild;
        if (snapshot.connectionState == ConnectionState.waiting) {
          scrollChild = ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            children: const [
              SizedBox(height: 220),
              Center(child: CircularProgressIndicator()),
            ],
          );
        } else if (snapshot.hasError) {
          final message = snapshot.error is ApiException
              ? (snapshot.error as ApiException).message
              : 'Erro ao carregar pedidos.';
          scrollChild = ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            children: [
              const SizedBox(height: 220),
              Center(child: Text(message)),
            ],
          );
        } else {
          final orders = snapshot.data ?? [];
          if (orders.isEmpty) {
            scrollChild = ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              children: const [
                SizedBox(height: 220),
                Center(child: Text('Nenhum pedido encontrado.')),
              ],
            );
          } else {
            scrollChild = ListView.separated(
              physics: const AlwaysScrollableScrollPhysics(),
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
                    onTap: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(
                          builder: (_) => OrderDetailScreen(orderId: order.id),
                        ),
                      );
                    },
                  ),
                );
              },
              separatorBuilder: (_, __) => const SizedBox(height: 12),
              itemCount: orders.length,
            );
          }
        }
        return RefreshIndicator(onRefresh: _refresh, child: scrollChild);
      },
    );
  }
}

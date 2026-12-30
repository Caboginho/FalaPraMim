import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/deliveries/delivery_tracking_card.dart';
import 'package:falapramim/src/models/order.dart';
import 'package:falapramim/src/models/task.dart';

class OrderDetailScreen extends StatefulWidget {
  const OrderDetailScreen({super.key, required this.orderId});

  final String orderId;

  @override
  State<OrderDetailScreen> createState() => _OrderDetailScreenState();
}

class _OrderDetailScreenState extends State<OrderDetailScreen> {
  Future<Order>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= context.read<AppState>().orderRepository.getOrderDetail(
      widget.orderId,
    );
  }

  Future<void> _refresh() async {
    final future = context.read<AppState>().orderRepository.getOrderDetail(
      widget.orderId,
    );
    setState(() => _future = future);
    try {
      await future;
    } catch (_) {
      // FutureBuilder apresenta o erro mantendo o mesmo ponto de entrada.
    }
  }

  @override
  Widget build(BuildContext context) {
    // Detalhes do pedido com status e timeline das tarefas.
    final state = context.watch<AppState>();
    return Scaffold(
      appBar: AppBar(
        title: const Text('Detalhes do Pedido'),
        actions: [
          IconButton(
            tooltip: 'Atualizar pedido e posição da entrega',
            onPressed: _refresh,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: FutureBuilder<Order>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            final message = snapshot.error is ApiException
                ? (snapshot.error as ApiException).message
                : 'Erro ao carregar pedido.';
            return Center(child: Text(message));
          }
          final order = snapshot.data;
          if (order == null) {
            return const Center(child: Text('Pedido nao encontrado.'));
          }
          final tasks = order.schedule?.tasks ?? [];
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(
                'Status: ${order.status}',
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
              if (order.appointment != null) ...[
                const SizedBox(height: 12),
                Card(
                  child: ListTile(
                    leading: const Icon(Icons.calendar_month),
                    title: const Text('Atendimento agendado'),
                    subtitle: Text(
                      '${order.appointment!.localStartAt.substring(0, 16).replaceFirst('T', ' ')} '
                      '(${order.appointment!.timezone}) · ${order.appointment!.status}',
                    ),
                  ),
                ),
              ],
              if (order.delivery != null) ...[
                const SizedBox(height: 12),
                DeliveryTrackingCard(delivery: order.delivery!),
              ],
              if (order.items?.isNotEmpty ?? false) ...[
                const SizedBox(height: 16),
                const Text(
                  'Itens do pedido',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                ),
                ...order.items!.map(
                  (item) => ListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(
                      item.nameSnapshot.isEmpty
                          ? 'Item ${item.productId}'
                          : item.nameSnapshot,
                    ),
                    subtitle: Text('${item.quantity} unidade(s)'),
                    trailing: Text(
                      formatCurrency(
                        item.unitPriceCents * item.quantity,
                        currency: item.currency,
                      ),
                    ),
                  ),
                ),
              ],
              if (tasks.isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(
                  'Sugestao (tarefas): ${_suggestedTaskStatus(tasks)}',
                  style: const TextStyle(color: Color(0xFF757575)),
                ),
              ],
              const SizedBox(height: 8),
              Text(
                'Total: ${formatCurrency(order.totalCents, currency: order.currency)}',
                style: const TextStyle(fontSize: 16),
              ),
              const SizedBox(height: 8),
              Text(
                'Entrega: ${order.deliveryMethod}',
                style: const TextStyle(fontSize: 14),
              ),
              Text(
                'Pagamento: ${order.paymentPlan}',
                style: const TextStyle(fontSize: 14),
              ),
              if (order.shippingAddress != null &&
                  order.shippingAddress!.isNotEmpty)
                Text(
                  'Endereco: ${order.shippingAddress}',
                  style: const TextStyle(fontSize: 14),
                ),
              if (order.status == 'CREATED' &&
                  order.userId == state.userId) ...[
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () => _cancelOrder(order.id),
                  icon: const Icon(Icons.cancel_outlined),
                  label: const Text('Cancelar pedido'),
                ),
              ],
              const SizedBox(height: 16),
              const Text(
                'Timeline',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              if (tasks.isEmpty)
                const Text('Nenhuma tarefa cadastrada.')
              else
                ...tasks.map(_buildTaskTile),
            ],
          );
        },
      ),
    );
  }

  Future<void> _cancelOrder(String orderId) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Cancelar pedido?'),
        content: const Text(
          'O estoque reservado será liberado. Essa ação não pode ser desfeita.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: const Text('Voltar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: const Text('Cancelar pedido'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      final order = await context.read<AppState>().cancelOrder(orderId);
      if (!mounted) return;
      setState(() => _future = Future.value(order));
      showMessage(context, 'Pedido cancelado e estoque liberado.');
    } on ApiException catch (error) {
      if (!mounted) return;
      showMessage(context, error.message);
    } catch (_) {
      if (!mounted) return;
      showMessage(context, 'Não foi possível cancelar o pedido.');
    }
  }

  Widget _buildTaskTile(Task task) {
    return ListTile(
      contentPadding: EdgeInsets.zero,
      leading: _statusIcon(task.status),
      title: Text(task.title),
      subtitle: Text(task.status),
    );
  }

  Widget _statusIcon(String status) {
    switch (status) {
      case 'DONE':
        return const Icon(Icons.check_circle, color: Colors.green);
      case 'DOING':
        return const Icon(Icons.play_circle, color: Colors.orange);
      case 'BLOCKED':
        return const Icon(Icons.block, color: Colors.red);
      case 'CANCELED':
        return const Icon(Icons.cancel, color: Colors.grey);
      default:
        return const Icon(Icons.radio_button_unchecked, color: Colors.blueGrey);
    }
  }

  String _suggestedTaskStatus(List<Task> tasks) {
    if (tasks.any((task) => task.status == 'BLOCKED')) {
      return 'BLOCKED';
    }
    if (tasks.any((task) => task.status == 'DOING')) {
      return 'DOING';
    }
    if (tasks.isNotEmpty && tasks.every((task) => task.status == 'DONE')) {
      return 'DONE';
    }
    if (tasks.any((task) => task.status == 'CANCELED')) {
      return 'CANCELED';
    }
    return 'PENDING';
  }
}

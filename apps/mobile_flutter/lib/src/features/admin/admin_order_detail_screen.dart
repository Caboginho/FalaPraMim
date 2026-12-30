import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/features/deliveries/delivery_tracking_card.dart';
import 'package:falapramim/src/models/order.dart';
import 'package:falapramim/src/models/task.dart';

class AdminOrderDetailScreen extends StatefulWidget {
  const AdminOrderDetailScreen({super.key, required this.orderId});

  final String orderId;

  @override
  State<AdminOrderDetailScreen> createState() => _AdminOrderDetailScreenState();
}

class _AdminOrderDetailScreenState extends State<AdminOrderDetailScreen> {
  Future<Order>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _loadOrder();
  }

  Future<Order> _loadOrder() {
    return context.read<AppState>().orderRepository.getOrderDetail(
      widget.orderId,
    );
  }

  Future<void> _refresh() async {
    setState(() {
      _future = _loadOrder();
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    // Detalhes do pedido com atualizacao de status e tarefas.
    return Scaffold(
      appBar: AppBar(
        title: const Text('Pedido (Admin)'),
        actions: [
          IconButton(icon: const Icon(Icons.refresh), onPressed: _refresh),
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
              const Text(
                'Status do pedido',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
              ),
              if (order.appointment != null) ...[
                const SizedBox(height: 8),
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
                DeliveryTrackingCard(
                  delivery: order.delivery!,
                  onDispatch:
                      {'CANCELED', 'COMPLETED'}.contains(order.status) ||
                          order.delivery!.status != 'REQUESTED'
                      ? null
                      : () => _dispatchDelivery(order),
                  onAssignCourier:
                      {'CANCELED', 'COMPLETED'}.contains(order.status)
                      ? null
                      : () => _assignCourier(order),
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
              AppDropdownField<String>(
                value: order.status,
                items: const [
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
                  DropdownMenuItem(value: 'CANCELED', child: Text('CANCELED')),
                ],
                onChanged: (value) async {
                  if (value == null || value == order.status) {
                    return;
                  }
                  await _updateOrderStatus(value);
                },
              ),
              const SizedBox(height: 16),
              const Text(
                'Tarefas',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              if (tasks.isEmpty)
                const Text('Nenhuma tarefa cadastrada.')
              else
                ...tasks.map(_buildTaskRow),
            ],
          );
        },
      ),
    );
  }

  Widget _buildTaskRow(Task task) {
    return Card(
      child: ListTile(
        title: Text(task.title),
        subtitle: Text('Posicao ${task.position}'),
        trailing: AppDropdown<String>(
          value: task.status,
          items: const [
            DropdownMenuItem(value: 'PENDING', child: Text('PENDING')),
            DropdownMenuItem(value: 'DOING', child: Text('DOING')),
            DropdownMenuItem(value: 'BLOCKED', child: Text('BLOCKED')),
            DropdownMenuItem(value: 'DONE', child: Text('DONE')),
            DropdownMenuItem(value: 'CANCELED', child: Text('CANCELED')),
          ],
          onChanged: (value) async {
            if (value == null || value == task.status) {
              return;
            }
            await _updateTaskStatus(task, value);
          },
        ),
      ),
    );
  }

  Future<void> _updateOrderStatus(String status) async {
    try {
      await context.read<AppState>().orderRepository.updateOrderStatus(
        widget.orderId,
        status,
      );
      if (!mounted) return;
      context.read<AppState>().bumpOrders();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao atualizar status.');
    }
  }

  Future<void> _assignCourier(Order order) async {
    final businessId = order.businessId;
    if (businessId == null) return;
    try {
      final members = await context
          .read<AppState>()
          .businessRepository
          .listMembers(businessId);
      if (!mounted) return;
      final couriers = members
          .where(
            (member) => member.role == 'courier' && member.status == 'active',
          )
          .toList();
      if (couriers.isEmpty) {
        showMessage(
          context,
          'Adicione um entregador ativo à equipe do negócio.',
        );
        return;
      }
      final selectedId = await showDialog<String>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Atribuir entregador'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final courier in couriers)
                ListTile(
                  leading: const Icon(Icons.delivery_dining),
                  title: Text(courier.name ?? courier.email),
                  subtitle: Text(courier.email),
                  onTap: () => Navigator.of(dialogContext).pop(courier.userId),
                ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancelar'),
            ),
          ],
        ),
      );
      if (selectedId == null || !mounted) return;
      await context.read<AppState>().orderRepository.assignCourier(
        orderId: order.id,
        courierUserId: selectedId,
      );
      if (!mounted) return;
      context.read<AppState>().bumpOrders();
      await _refresh();
      if (mounted) showMessage(context, 'Entregador atribuído ao pedido.');
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) {
        showMessage(context, 'Não foi possível atribuir o entregador.');
      }
    }
  }

  Future<void> _dispatchDelivery(Order order) async {
    try {
      await context.read<AppState>().orderRepository.dispatchDelivery(order.id);
      if (!mounted) return;
      context.read<AppState>().bumpOrders();
      await _refresh();
      if (mounted) {
        showMessage(context, 'Corrida disponibilizada aos entregadores.');
      }
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) {
        showMessage(context, 'Não foi possível despachar a entrega.');
      }
    }
  }

  Future<void> _updateTaskStatus(Task task, String status) async {
    try {
      await context.read<AppState>().orderRepository.updateTaskStatus(
        task.id,
        status,
      );
      if (!mounted) return;
      context.read<AppState>().bumpOrders();
      await _refresh();
    } on ApiException catch (error) {
      if (!mounted) return;
      _showMessage(error.message);
    } catch (_) {
      if (!mounted) return;
      _showMessage('Erro ao atualizar tarefa.');
    }
  }

  void _showMessage(String message) => showMessage(context, message);

  String _suggestedTaskStatus(List<Task> tasks) {
    // Sugere status macro baseado no andamento das tarefas.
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

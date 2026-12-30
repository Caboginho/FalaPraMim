import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/service_scheduling.dart';

class CartScreen extends StatefulWidget {
  const CartScreen({super.key, this.scrollController});

  final ScrollController? scrollController;

  @override
  State<CartScreen> createState() => _CartScreenState();
}

class _CartScreenState extends State<CartScreen> {
  String _deliveryMethod = 'pickup';
  String _paymentPlan = 'pix_full';
  final TextEditingController _shippingController = TextEditingController();
  ServiceSlot? _selectedServiceSlot;
  String? _serviceSignature;

  @override
  void dispose() {
    _shippingController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // Carrinho com ajuste de quantidades e configuracao de entrega/pagamento.
    return Consumer<AppState>(
      builder: (context, state, _) {
        final items = state.cartItems;
        final serviceItems = items
            .where((item) => item.product.kind == 'service')
            .toList();
        final signature = serviceItems
            .map((item) => '${item.product.id}:${item.quantity}')
            .join('|');
        if (signature != _serviceSignature) {
          _serviceSignature = signature;
          _selectedServiceSlot = null;
        }
        final hasPhysicalItems = items.any(
          (item) => item.product.kind == 'product',
        );
        if (items.isEmpty) {
          return const Center(child: Text('Seu carrinho esta vazio.'));
        }
        return Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            children: [
              Expanded(
                child: ListView.separated(
                  controller: widget.scrollController,
                  itemBuilder: (context, index) {
                    final item = items[index];
                    return Container(
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      decoration: const BoxDecoration(
                        border: Border(
                          bottom: BorderSide(color: Color(0xFFF5F5F5)),
                        ),
                      ),
                      child: Row(
                        children: [
                          Container(
                            width: 72,
                            height: 72,
                            decoration: BoxDecoration(
                              color: const Color(0xFFF5F5F5),
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: const Icon(
                              Icons.inventory_2_outlined,
                              color: Colors.black26,
                            ),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  item.product.name,
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  formatCurrency(
                                    item.product.priceCents,
                                    currency: item.product.currency,
                                  ),
                                  style: const TextStyle(
                                    color: Color(0xFFDA291C),
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                                const SizedBox(height: 8),
                                Row(
                                  children: [
                                    _QuantityButton(
                                      icon: Icons.remove,
                                      onPressed: () => state.updateQuantity(
                                        item.product,
                                        item.quantity - 1,
                                      ),
                                    ),
                                    Padding(
                                      padding: const EdgeInsets.symmetric(
                                        horizontal: 8,
                                      ),
                                      child: Text(item.quantity.toString()),
                                    ),
                                    _QuantityButton(
                                      icon: Icons.add,
                                      onPressed: () => state.updateQuantity(
                                        item.product,
                                        item.quantity + 1,
                                      ),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                          IconButton(
                            onPressed: () =>
                                state.updateQuantity(item.product, 0),
                            icon: const Icon(
                              Icons.delete,
                              color: Color(0xFFF44336),
                            ),
                          ),
                        ],
                      ),
                    );
                  },
                  separatorBuilder: (_, __) => const SizedBox(height: 8),
                  itemCount: items.length,
                ),
              ),
              const SizedBox(height: 12),
              if (serviceItems.isNotEmpty) ...[
                _buildServiceAppointment(state, serviceItems),
                const SizedBox(height: 12),
              ],
              if (hasPhysicalItems) _buildDeliveryOptions(),
              if (hasPhysicalItems && _deliveryMethod == 'shipping') ...[
                const SizedBox(height: 12),
                AppTextField(
                  controller: _shippingController,
                  label: 'Endereco para envio',
                  maxLines: 3,
                ),
              ],
              const SizedBox(height: 12),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'Total: ${formatCurrency(state.cartTotalCents, currency: state.cartCurrency)}',
                    style: const TextStyle(
                      fontWeight: FontWeight.bold,
                      color: Color(0xFFDA291C),
                      fontSize: 16,
                    ),
                  ),
                  PrimaryButton(
                    onPressed: () async {
                      if (serviceItems.isNotEmpty &&
                          _selectedServiceSlot == null) {
                        showMessage(
                          context,
                          'Escolha data e horário para o serviço.',
                        );
                        return;
                      }
                      if (!state.isLoggedIn) {
                        showMessage(
                          context,
                          'Faca login para finalizar o pedido.',
                        );
                        return;
                      }
                      if (_deliveryMethod == 'shipping' &&
                          _shippingController.text.trim().isEmpty) {
                        showMessage(context, 'Informe o endereco para envio.');
                        return;
                      }
                      final effectiveDeliveryMethod = hasPhysicalItems
                          ? _deliveryMethod
                          : 'pickup';
                      final effectivePaymentPlan =
                          effectiveDeliveryMethod == 'pickup'
                          ? _paymentPlan
                          : 'pix_full';
                      try {
                        final order = await state.checkout(
                          deliveryMethod: effectiveDeliveryMethod,
                          paymentPlan: effectivePaymentPlan,
                          shippingAddress:
                              hasPhysicalItems && _deliveryMethod == 'shipping'
                              ? _shippingController.text.trim()
                              : null,
                          appointmentStartAt: _selectedServiceSlot?.startsAt,
                        );
                        if (!context.mounted) return;
                        if (order == null) {
                          showMessage(context, 'Carrinho vazio.');
                        } else {
                          showMessage(context, 'Pedido criado com sucesso.');
                        }
                      } on ApiException catch (error) {
                        if (!context.mounted) return;
                        showMessage(context, error.message);
                      } catch (_) {
                        if (!context.mounted) return;
                        showMessage(context, 'Erro ao finalizar pedido.');
                      }
                    },
                    label: 'Finalizar pedido',
                    fullWidth: false,
                  ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildServiceAppointment(AppState state, List<CartItem> serviceItems) {
    final businessIds = serviceItems
        .map((item) => item.product.businessId)
        .whereType<String>()
        .toSet();
    final businessId =
        serviceItems.every((item) => item.product.businessId != null) &&
            businessIds.length == 1
        ? businessIds.single
        : null;
    final selectedLabel = _selectedServiceSlot == null
        ? 'Escolher horário'
        : '${_selectedServiceSlot!.localStartAt.substring(0, 16).replaceFirst('T', ' ')} '
              '(${_selectedServiceSlot!.timezone})';
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Agendamento do serviço',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 4),
            const Text('Escolha uma vaga disponível no fuso do negócio.'),
            if (businessId == null)
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Text(
                  'Os serviços do carrinho precisam pertencer ao mesmo negócio.',
                ),
              )
            else
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: OutlinedButton.icon(
                  onPressed: () =>
                      _chooseServiceSlot(state, businessId, serviceItems),
                  icon: const Icon(Icons.calendar_month),
                  label: Text(selectedLabel),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Future<void> _chooseServiceSlot(
    AppState state,
    String businessId,
    List<CartItem> serviceItems,
  ) async {
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final day = await showDatePicker(
      context: context,
      initialDate: today,
      firstDate: today,
      lastDate: today.add(const Duration(days: 90)),
      helpText: 'Data no fuso do negócio',
    );
    if (day == null || !mounted) return;
    try {
      final slots = await state.orderRepository.getAvailableServiceSlots(
        businessId: businessId,
        date: day,
        items: serviceItems
            .map(
              (item) => {
                'product_id': item.product.id,
                'quantity': item.quantity,
              },
            )
            .toList(),
      );
      if (!mounted) return;
      if (slots.isEmpty) {
        showMessage(
          context,
          'Sem vagas para esse dia. Confira a agenda do negócio ou escolha outra data.',
        );
        return;
      }
      final selected = await showModalBottomSheet<ServiceSlot>(
        context: context,
        isScrollControlled: true,
        builder: (context) => SafeArea(
          child: SizedBox(
            height: 420,
            child: ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: slots.length,
              separatorBuilder: (_, __) => const Divider(height: 1),
              itemBuilder: (context, index) {
                final slot = slots[index];
                return ListTile(
                  leading: const Icon(Icons.schedule),
                  title: Text(
                    slot.localStartAt.substring(0, 16).replaceFirst('T', ' '),
                  ),
                  subtitle: Text(slot.timezone),
                  onTap: () => Navigator.of(context).pop(slot),
                );
              },
            ),
          ),
        ),
      );
      if (selected != null && mounted) {
        setState(() => _selectedServiceSlot = selected);
      }
    } on ApiException catch (error) {
      if (mounted) showMessage(context, error.message);
    } catch (_) {
      if (mounted) showMessage(context, 'Não foi possível consultar a agenda.');
    }
  }

  Widget _buildDeliveryOptions() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Entrega', style: TextStyle(fontWeight: FontWeight.bold)),
        const SizedBox(height: 8),
        AppDropdownField<String>(
          value: _deliveryMethod,
          items: const [
            DropdownMenuItem(value: 'pickup', child: Text('Retirada na loja')),
            DropdownMenuItem(
              value: 'shipping',
              child: Text('Enviar pelos correios'),
            ),
          ],
          onChanged: (value) {
            if (value == null) {
              return;
            }
            setState(() {
              _deliveryMethod = value;
              if (_deliveryMethod != 'pickup') {
                _paymentPlan = 'pix_full';
              }
            });
          },
        ),
        if (_deliveryMethod == 'pickup') ...[
          const SizedBox(height: 12),
          const Text(
            'Pagamento',
            style: TextStyle(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 8),
          AppDropdownField<String>(
            value: _paymentPlan,
            items: const [
              DropdownMenuItem(value: 'pix_full', child: Text('Pix a vista')),
              DropdownMenuItem(
                value: 'pix_split',
                child: Text('Pix em 2 etapas'),
              ),
            ],
            onChanged: (value) {
              if (value == null) {
                return;
              }
              setState(() => _paymentPlan = value);
            },
          ),
        ],
      ],
    );
  }
}

class _QuantityButton extends StatelessWidget {
  const _QuantityButton({required this.icon, required this.onPressed});

  final IconData icon;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onPressed,
      borderRadius: BorderRadius.circular(6),
      child: Container(
        width: 32,
        height: 32,
        decoration: BoxDecoration(
          color: const Color(0xFFF5F5F5),
          borderRadius: BorderRadius.circular(6),
        ),
        child: Icon(icon, size: 16),
      ),
    );
  }
}

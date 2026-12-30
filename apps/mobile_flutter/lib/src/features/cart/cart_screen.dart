import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';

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
              _buildDeliveryOptions(),
              if (_deliveryMethod == 'shipping') ...[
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
                      final effectivePaymentPlan = _deliveryMethod == 'pickup'
                          ? _paymentPlan
                          : 'pix_full';
                      try {
                        final order = await state.checkout(
                          deliveryMethod: _deliveryMethod,
                          paymentPlan: effectivePaymentPlan,
                          shippingAddress: _deliveryMethod == 'shipping'
                              ? _shippingController.text.trim()
                              : null,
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

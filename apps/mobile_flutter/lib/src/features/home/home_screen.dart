import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/features/admin/admin_screen.dart';
import 'package:falapramim/src/features/cart/cart_screen.dart';
import 'package:falapramim/src/features/catalog/catalog_screen.dart';
import 'package:falapramim/src/features/config/config_screen.dart';
import 'package:falapramim/src/features/deliveries/courier_deliveries_screen.dart';
import 'package:falapramim/src/features/orders/orders_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final screens = <Widget>[const CatalogScreen(), const CartScreen()];
    final items = <_HomeDestination>[
      const _HomeDestination(icon: Icons.storefront, label: 'Catálogo'),
      const _HomeDestination(icon: Icons.shopping_cart, label: 'Carrinho'),
    ];

    if (state.isLoggedIn) {
      screens.add(const OrdersScreen());
      items.add(
        const _HomeDestination(icon: Icons.receipt_long, label: 'Pedidos'),
      );
    }

    if (state.hasCourierMembership) {
      screens.add(const CourierDeliveriesScreen());
      items.add(
        const _HomeDestination(icon: Icons.local_shipping, label: 'Entregas'),
      );
    }

    if (state.isBusinessManager) {
      screens.add(const AdminScreen());
      items.add(
        const _HomeDestination(icon: Icons.admin_panel_settings, label: 'Loja'),
      );
    }

    screens.add(const ConfigScreen());
    items.add(const _HomeDestination(icon: Icons.settings, label: 'Config'));

    if (_index >= screens.length) {
      _index = 0;
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('FalaPraMim!'),
        actions: [
          if (state.isLoggedIn)
            IconButton(
              icon: const Icon(Icons.logout),
              onPressed: () async {
                await state.logout();
              },
              tooltip: 'Sair',
            ),
        ],
      ),
      body: LayoutBuilder(
        builder: (context, constraints) {
          // Reuse the same destinations and screens; adapt only navigation.
          final useRail = constraints.maxWidth >= 840;
          final content = IndexedStack(index: _index, children: screens);
          if (!useRail) return content;

          return Row(
            children: [
              NavigationRail(
                selectedIndex: _index,
                onDestinationSelected: (value) =>
                    setState(() => _index = value),
                labelType: constraints.maxWidth >= 1200
                    ? null
                    : NavigationRailLabelType.all,
                extended: constraints.maxWidth >= 1200,
                destinations: [
                  for (final item in items)
                    NavigationRailDestination(
                      icon: Icon(item.icon),
                      label: Text(item.label),
                    ),
                ],
              ),
              const VerticalDivider(width: 1),
              Expanded(
                child: Center(
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 1440),
                    child: content,
                  ),
                ),
              ),
            ],
          );
        },
      ),
      bottomNavigationBar: LayoutBuilder(
        builder: (context, constraints) {
          if (MediaQuery.sizeOf(context).width >= 840) {
            return const SizedBox.shrink();
          }
          return BottomNavigationBar(
            currentIndex: _index,
            onTap: (value) => setState(() => _index = value),
            items: [
              for (final item in items)
                BottomNavigationBarItem(
                  icon: Icon(item.icon),
                  label: item.label,
                ),
            ],
          );
        },
      ),
    );
  }
}

class _HomeDestination {
  const _HomeDestination({required this.icon, required this.label});

  final IconData icon;
  final String label;
}

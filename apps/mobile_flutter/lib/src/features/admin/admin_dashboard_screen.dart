import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/core/ui_components.dart';
import 'package:falapramim/src/core/ui_helpers.dart';
import 'package:falapramim/src/models/admin_dashboard.dart';

class AdminDashboardScreen extends StatefulWidget {
  const AdminDashboardScreen({super.key});

  @override
  State<AdminDashboardScreen> createState() => _AdminDashboardScreenState();
}

class _AdminDashboardScreenState extends State<AdminDashboardScreen> {
  Future<AdminDashboard>? _future;
  String _period = 'month';
  bool _accumulated = false;
  String _chartType = 'line';
  String _region = 'all';

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _loadDashboard();
  }

  Future<AdminDashboard> _loadDashboard() {
    return context.read<AppState>().adminRepository.getDashboard(
          period: _period,
          accumulated: _accumulated,
          region: _region,
        );
  }

  Future<void> _refresh() async {
    setState(() {
      _future = _loadDashboard();
    });
    await _future;
  }

  @override
  Widget build(BuildContext context) {
    // Painel consolidado com filtros e blocos de indicadores.
    return FutureBuilder<AdminDashboard>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snapshot.hasError) {
          final message = snapshot.error is ApiException
              ? (snapshot.error as ApiException).message
              : 'Erro ao carregar dashboard.';
          return Center(child: Text(message));
        }
        final dashboard = snapshot.data;
        if (dashboard == null) {
          return const Center(child: Text('Nenhum dado.'));
        }
        return RefreshIndicator(
          onRefresh: _refresh,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              _buildFilters(),
              const SizedBox(height: 16),
              _buildStats(dashboard.stats),
              const SizedBox(height: 16),
              _buildSalesChart(dashboard.sales),
              const SizedBox(height: 16),
              _buildTopProducts(dashboard.topProducts),
              const SizedBox(height: 16),
              _buildOrders(dashboard.recentOrders),
              const SizedBox(height: 16),
              _buildProducts(dashboard.products),
              const SizedBox(height: 16),
              _buildRegionChart(dashboard.customersByRegion),
              const SizedBox(height: 16),
              _buildRawMaterials(dashboard.rawMaterials),
              const SizedBox(height: 16),
              _buildPurchases(dashboard.purchases),
            ],
          ),
        );
      },
    );
  }

  Widget _buildFilters() {
    final titleStyle = Theme.of(context)
        .textTheme
        .titleLarge
        ?.copyWith(fontWeight: FontWeight.bold);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Dashboard',
          style: titleStyle,
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          children: [
            _periodButton('today', 'Hoje'),
            _periodButton('week', 'Semana'),
            _periodButton('month', 'Mes'),
            _periodButton('year', 'Ano'),
          ],
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 12,
          runSpacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            TertiaryButton(
              onPressed: () {
                setState(() {
                  _chartType = _chartType == 'line' ? 'bar' : 'line';
                });
                _refresh();
              },
              icon: Icons.show_chart,
              child: Text(_chartType == 'line' ? 'Linha' : 'Barras'),
            ),
            TertiaryButton(
              onPressed: () {
                setState(() => _accumulated = !_accumulated);
                _refresh();
              },
              icon: Icons.stacked_line_chart,
              child: Text(_accumulated ? 'Acumulado' : 'Especifico'),
            ),
            AppDropdown<String>(
              value: _region,
              onChanged: (value) {
                if (value == null) {
                  return;
                }
                setState(() => _region = value);
                _refresh();
              },
              items: const [
                DropdownMenuItem(value: 'all', child: Text('Todas regioes')),
                DropdownMenuItem(value: 'north', child: Text('Norte')),
                DropdownMenuItem(value: 'northeast', child: Text('Nordeste')),
                DropdownMenuItem(value: 'south', child: Text('Sul')),
                DropdownMenuItem(value: 'southeast', child: Text('Sudeste')),
                DropdownMenuItem(value: 'midwest', child: Text('Centro-Oeste')),
              ],
            ),
          ],
        ),
      ],
    );
  }

  Widget _periodButton(String value, String label) {
    final isActive = _period == value;
    return ChoiceChip(
      label: Text(label),
      selected: isActive,
      onSelected: (_) {
        setState(() => _period = value);
        _refresh();
      },
    );
  }

  Widget _buildStats(DashboardStats stats) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final width = constraints.maxWidth;
        final crossAxisCount = width >= 900 ? 4 : 2;
        final aspectRatio = width >= 900 ? 2.8 : 2.2;
        return GridView.count(
          crossAxisCount: crossAxisCount,
          childAspectRatio: aspectRatio,
          shrinkWrap: true,
          crossAxisSpacing: 12,
          mainAxisSpacing: 12,
          physics: const NeverScrollableScrollPhysics(),
          children: [
            _statCard(
              'Receita',
              formatCurrency(stats.revenueCents),
              stats.revenueChange,
              Icons.payments,
            ),
            _statCard(
              'Pedidos',
              stats.orders.toString(),
              stats.ordersChange,
              Icons.shopping_cart,
            ),
            _statCard(
              'Clientes',
              stats.customers.toString(),
              stats.customersChange,
              Icons.people_alt,
            ),
            _statCard(
              'Ticket medio',
              formatCurrency(stats.avgOrderCents),
              stats.avgOrderChange,
              Icons.analytics,
            ),
          ],
        );
      },
    );
  }

  Widget _statCard(String label, String value, int change, IconData icon) {
    final isPositive = change >= 0;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Row(
          children: [
            CircleAvatar(
              backgroundColor: const Color(0xFFFFE9B0),
              child: Icon(icon, color: const Color(0xFF2B2B2B)),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    value,
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                  Text(label, style: const TextStyle(color: Color(0xFF757575))),
                ],
              ),
            ),
            Text(
              '${change > 0 ? '+' : ''}$change%',
              style: TextStyle(
                color: isPositive ? Colors.green : Colors.red,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildSalesChart(DashboardSeries series) {
    if (series.labels.isEmpty || series.values.isEmpty) {
      return const SizedBox.shrink();
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _sectionTitle('Vendas por periodo'),
            const SizedBox(height: 12),
            SizedBox(
              height: 220,
              child: _chartType == 'line'
                  ? LineChart(_buildLineChart(series))
                  : BarChart(_buildBarChart(series)),
            ),
          ],
        ),
      ),
    );
  }

  LineChartData _buildLineChart(DashboardSeries series) {
    final primary = Theme.of(context).colorScheme.primary;
    return LineChartData(
      gridData: const FlGridData(show: false),
      titlesData: FlTitlesData(
        leftTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        rightTitles:
            const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        bottomTitles: AxisTitles(
          sideTitles: SideTitles(
            showTitles: true,
            reservedSize: 28,
            interval: series.labels.length > 8 ? 4 : 1,
            getTitlesWidget: (value, meta) {
              final index = value.toInt();
              if (index < 0 || index >= series.labels.length) {
                return const SizedBox.shrink();
              }
              return Text(series.labels[index],
                  style: const TextStyle(fontSize: 10));
            },
          ),
        ),
      ),
      borderData: FlBorderData(show: false),
      lineBarsData: [
        LineChartBarData(
          spots: series.values
              .asMap()
              .entries
              .map((entry) =>
                  FlSpot(entry.key.toDouble(), entry.value.toDouble()))
              .toList(),
          isCurved: true,
          color: primary,
          barWidth: 2,
          dotData: const FlDotData(show: false),
          belowBarData: BarAreaData(
            show: true,
            color: primary.withValues(alpha: 0.2),
          ),
        ),
      ],
    );
  }

  BarChartData _buildBarChart(DashboardSeries series) {
    final primary = Theme.of(context).colorScheme.primary;
    return BarChartData(
      gridData: const FlGridData(show: false),
      titlesData: FlTitlesData(
        leftTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        rightTitles:
            const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        topTitles: const AxisTitles(sideTitles: SideTitles(showTitles: false)),
        bottomTitles: AxisTitles(
          sideTitles: SideTitles(
            showTitles: true,
            reservedSize: 28,
            interval: series.labels.length > 8 ? 4 : 1,
            getTitlesWidget: (value, meta) {
              final index = value.toInt();
              if (index < 0 || index >= series.labels.length) {
                return const SizedBox.shrink();
              }
              return Text(series.labels[index],
                  style: const TextStyle(fontSize: 10));
            },
          ),
        ),
      ),
      borderData: FlBorderData(show: false),
      barGroups: series.values
          .asMap()
          .entries
          .map(
            (entry) => BarChartGroupData(
              x: entry.key,
              barRods: [
                BarChartRodData(
                  toY: entry.value.toDouble(),
                  color: primary,
                  width: 8,
                  borderRadius: BorderRadius.circular(2),
                ),
              ],
            ),
          )
          .toList(),
    );
  }

  Widget _buildTopProducts(List<DashboardTopProduct> products) {
    if (products.isEmpty) {
      return const SizedBox.shrink();
    }
    final total = products.fold<int>(0, (sum, item) => sum + item.revenueCents);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _sectionTitle('Produtos mais vendidos'),
            const SizedBox(height: 12),
            SizedBox(
              height: 200,
              child: PieChart(
                PieChartData(
                  sectionsSpace: 2,
                  centerSpaceRadius: 32,
                  sections: products.asMap().entries.map((entry) {
                    final value = entry.value.revenueCents;
                    final percent = total == 0 ? 0.0 : value / total;
                    return PieChartSectionData(
                      value: value.toDouble(),
                      title: '${(percent * 100).toStringAsFixed(0)}%',
                      radius: 70,
                      color: _colorPalette(context, entry.key),
                      titleStyle:
                          const TextStyle(fontSize: 11, color: Colors.white),
                    );
                  }).toList(),
                ),
              ),
            ),
            const SizedBox(height: 12),
            ...products.map(
              (product) => Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Expanded(child: Text(product.name)),
                    Text(formatCurrency(product.revenueCents)),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildOrders(List<DashboardOrderSummary> orders) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _sectionTitle('Pedidos recentes'),
            const SizedBox(height: 12),
            ...orders.map(
              (order) => ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(order.customer),
                subtitle: Text(
                  '${order.status} · ${order.items} itens',
                ),
                trailing: Text(formatCurrency(order.amountCents)),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildProducts(List<DashboardProductSummary> products) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _sectionTitle('Produtos e servicos'),
            const SizedBox(height: 12),
            ...products.map(
              (product) => ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(product.name),
                subtitle: Text(
                  '${product.category ?? 'sem categoria'} · estoque ${product.stockQty}',
                ),
                trailing: Text(formatCurrency(product.priceCents)),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRegionChart(List<DashboardRegionItem> regions) {
    if (regions.isEmpty) {
      return const SizedBox.shrink();
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _sectionTitle('Clientes por regiao'),
            const SizedBox(height: 12),
            SizedBox(
              height: 200,
              child: BarChart(
                BarChartData(
                  gridData: const FlGridData(show: false),
                  titlesData: FlTitlesData(
                    leftTitles: const AxisTitles(
                        sideTitles: SideTitles(showTitles: false)),
                    rightTitles: const AxisTitles(
                        sideTitles: SideTitles(showTitles: false)),
                    topTitles: const AxisTitles(
                        sideTitles: SideTitles(showTitles: false)),
                    bottomTitles: AxisTitles(
                      sideTitles: SideTitles(
                        showTitles: true,
                        getTitlesWidget: (value, meta) {
                          final index = value.toInt();
                          if (index < 0 || index >= regions.length) {
                            return const SizedBox.shrink();
                          }
                          return Text(
                            _regionLabel(regions[index].region),
                            style: const TextStyle(fontSize: 10),
                          );
                        },
                      ),
                    ),
                  ),
                  borderData: FlBorderData(show: false),
                  barGroups: regions
                      .asMap()
                      .entries
                      .map(
                        (entry) => BarChartGroupData(
                          x: entry.key,
                          barRods: [
                            BarChartRodData(
                              toY: entry.value.count.toDouble(),
                              color: const Color(0xFFFFC72C),
                              width: 14,
                              borderRadius: BorderRadius.circular(3),
                            ),
                          ],
                        ),
                      )
                      .toList(),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildRawMaterials(List<DashboardRawMaterial> materials) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _sectionTitle('Materia-prima'),
            const SizedBox(height: 12),
            ...materials.map(
              (material) => ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(material.name),
                subtitle: Text(
                  '${material.stockQty} ${material.unit} · minimo ${material.minStockQty}',
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildPurchases(List<DashboardPurchase> purchases) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _sectionTitle('Compras recentes'),
            const SizedBox(height: 12),
            ...purchases.map(
              (purchase) => ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(purchase.supplierName),
                subtitle: Text(purchase.status),
                trailing: Text(formatCurrency(purchase.totalCents)),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _sectionTitle(String label) {
    final style = Theme.of(context)
        .textTheme
        .titleMedium
        ?.copyWith(fontWeight: FontWeight.bold);
    return Text(label, style: style);
  }

  Color _colorPalette(BuildContext context, int index) {
    final scheme = Theme.of(context).colorScheme;
    final colors = [
      scheme.primary,
      scheme.secondary,
      const Color(0xFF36A2EB),
      const Color(0xFF4BC0C0),
      const Color(0xFF9966FF),
    ];
    return colors[index % colors.length];
  }

  String _regionLabel(String region) {
    switch (region) {
      case 'north':
        return 'N';
      case 'northeast':
        return 'NE';
      case 'south':
        return 'S';
      case 'southeast':
        return 'SE';
      case 'midwest':
        return 'CO';
      default:
        return region.isEmpty ? '--' : region.substring(0, 2).toUpperCase();
    }
  }
}

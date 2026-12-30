class DashboardStats {
  DashboardStats({
    required this.revenueCents,
    required this.orders,
    required this.customers,
    required this.avgOrderCents,
    required this.revenueChange,
    required this.ordersChange,
    required this.customersChange,
    required this.avgOrderChange,
  });

  final int revenueCents;
  final int orders;
  final int customers;
  final int avgOrderCents;
  final int revenueChange;
  final int ordersChange;
  final int customersChange;
  final int avgOrderChange;

  factory DashboardStats.fromJson(Map<String, dynamic> json) {
    return DashboardStats(
      revenueCents: json['revenue_cents'] as int,
      orders: json['orders'] as int,
      customers: json['customers'] as int,
      avgOrderCents: json['avg_order_cents'] as int,
      revenueChange: json['revenue_change'] as int,
      ordersChange: json['orders_change'] as int,
      customersChange: json['customers_change'] as int,
      avgOrderChange: json['avg_order_change'] as int,
    );
  }
}

class DashboardSeries {
  DashboardSeries({required this.labels, required this.values});

  final List<String> labels;
  final List<int> values;

  factory DashboardSeries.fromJson(Map<String, dynamic> json) {
    return DashboardSeries(
      labels: (json['labels'] as List<dynamic>).map((e) => e.toString()).toList(),
      values: (json['values'] as List<dynamic>).map((e) => e as int).toList(),
    );
  }
}

class DashboardTopProduct {
  DashboardTopProduct({
    required this.productId,
    required this.name,
    required this.quantity,
    required this.revenueCents,
  });

  final String productId;
  final String name;
  final int quantity;
  final int revenueCents;

  factory DashboardTopProduct.fromJson(Map<String, dynamic> json) {
    return DashboardTopProduct(
      productId: json['product_id'] as String,
      name: json['name'] as String,
      quantity: json['quantity'] as int,
      revenueCents: json['revenue_cents'] as int,
    );
  }
}

class DashboardOrderSummary {
  DashboardOrderSummary({
    required this.id,
    required this.customer,
    required this.date,
    required this.amountCents,
    required this.status,
    required this.items,
    required this.paymentLabel,
  });

  final String id;
  final String customer;
  final DateTime date;
  final int amountCents;
  final String status;
  final int items;
  final String paymentLabel;

  factory DashboardOrderSummary.fromJson(Map<String, dynamic> json) {
    return DashboardOrderSummary(
      id: json['id'] as String,
      customer: json['customer'] as String,
      date: DateTime.parse(json['date'] as String),
      amountCents: json['amount_cents'] as int,
      status: json['status'] as String,
      items: json['items'] as int,
      paymentLabel: json['payment_label'] as String,
    );
  }
}

class DashboardProductSummary {
  DashboardProductSummary({
    required this.id,
    required this.name,
    required this.category,
    required this.priceCents,
    required this.stockQty,
    required this.isActive,
    required this.featured,
    required this.kind,
  });

  final String id;
  final String name;
  final String? category;
  final int priceCents;
  final int stockQty;
  final bool isActive;
  final bool featured;
  final String kind;

  factory DashboardProductSummary.fromJson(Map<String, dynamic> json) {
    return DashboardProductSummary(
      id: json['id'] as String,
      name: json['name'] as String,
      category: json['category'] as String?,
      priceCents: json['price_cents'] as int,
      stockQty: json['stock_qty'] as int,
      isActive: json['is_active'] as bool,
      featured: json['featured'] as bool,
      kind: json['kind'] as String,
    );
  }
}

class DashboardRegionItem {
  DashboardRegionItem({required this.region, required this.count});

  final String region;
  final int count;

  factory DashboardRegionItem.fromJson(Map<String, dynamic> json) {
    return DashboardRegionItem(
      region: json['region'] as String,
      count: json['count'] as int,
    );
  }
}

class DashboardRawMaterial {
  DashboardRawMaterial({
    required this.id,
    required this.name,
    required this.unit,
    required this.stockQty,
    required this.minStockQty,
  });

  final String id;
  final String name;
  final String unit;
  final int stockQty;
  final int minStockQty;

  factory DashboardRawMaterial.fromJson(Map<String, dynamic> json) {
    return DashboardRawMaterial(
      id: json['id'] as String,
      name: json['name'] as String,
      unit: json['unit'] as String,
      stockQty: json['stock_qty'] as int,
      minStockQty: json['min_stock_qty'] as int,
    );
  }
}

class DashboardPurchase {
  DashboardPurchase({
    required this.id,
    required this.supplierName,
    required this.status,
    required this.totalCents,
    required this.createdAt,
  });

  final String id;
  final String supplierName;
  final String status;
  final int totalCents;
  final DateTime createdAt;

  factory DashboardPurchase.fromJson(Map<String, dynamic> json) {
    return DashboardPurchase(
      id: json['id'] as String,
      supplierName: json['supplier_name'] as String,
      status: json['status'] as String,
      totalCents: json['total_cents'] as int,
      createdAt: DateTime.parse(json['created_at'] as String),
    );
  }
}

class AdminDashboard {
  AdminDashboard({
    required this.stats,
    required this.sales,
    required this.topProducts,
    required this.recentOrders,
    required this.products,
    required this.customersByRegion,
    required this.rawMaterials,
    required this.purchases,
  });

  final DashboardStats stats;
  final DashboardSeries sales;
  final List<DashboardTopProduct> topProducts;
  final List<DashboardOrderSummary> recentOrders;
  final List<DashboardProductSummary> products;
  final List<DashboardRegionItem> customersByRegion;
  final List<DashboardRawMaterial> rawMaterials;
  final List<DashboardPurchase> purchases;

  factory AdminDashboard.fromJson(Map<String, dynamic> json) {
    return AdminDashboard(
      stats: DashboardStats.fromJson(json['stats'] as Map<String, dynamic>),
      sales: DashboardSeries.fromJson(json['sales'] as Map<String, dynamic>),
      topProducts: (json['top_products'] as List<dynamic>)
          .map((item) => DashboardTopProduct.fromJson(item as Map<String, dynamic>))
          .toList(),
      recentOrders: (json['recent_orders'] as List<dynamic>)
          .map((item) => DashboardOrderSummary.fromJson(item as Map<String, dynamic>))
          .toList(),
      products: (json['products'] as List<dynamic>)
          .map((item) => DashboardProductSummary.fromJson(item as Map<String, dynamic>))
          .toList(),
      customersByRegion: (json['customers_by_region'] as List<dynamic>)
          .map((item) => DashboardRegionItem.fromJson(item as Map<String, dynamic>))
          .toList(),
      rawMaterials: (json['raw_materials'] as List<dynamic>)
          .map((item) => DashboardRawMaterial.fromJson(item as Map<String, dynamic>))
          .toList(),
      purchases: (json['purchases'] as List<dynamic>)
          .map((item) => DashboardPurchase.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
  }
}

class OrderItem {
  OrderItem({
    required this.id,
    required this.productId,
    required this.quantity,
    required this.unitPriceCents,
    this.nameSnapshot = '',
    this.currency = 'BRL',
  });

  final String id;
  final String productId;
  final int quantity;
  final int unitPriceCents;
  final String nameSnapshot;
  final String currency;

  factory OrderItem.fromJson(Map<String, dynamic> json) {
    return OrderItem(
      id: json['id'] as String,
      productId: json['product_id'] as String,
      quantity: json['quantity'] as int,
      unitPriceCents: json['unit_price_cents'] as int,
      nameSnapshot: json['name_snapshot'] as String? ?? '',
      currency: json['currency'] as String? ?? 'BRL',
    );
  }
}

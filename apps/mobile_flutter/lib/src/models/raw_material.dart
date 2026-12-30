class RawMaterialSourceProduct {
  RawMaterialSourceProduct({
    required this.id,
    required this.name,
    this.ownerEmail,
  });

  final String id;
  final String name;
  final String? ownerEmail;

  factory RawMaterialSourceProduct.fromJson(Map<String, dynamic> json) {
    return RawMaterialSourceProduct(
      id: json['id'] as String,
      name: json['name'] as String,
      ownerEmail: json['owner_email'] as String?,
    );
  }
}

class RawMaterial {
  RawMaterial({
    required this.id,
    required this.name,
    required this.unit,
    required this.stockQty,
    required this.minStockQty,
    required this.costCents,
    required this.isActive,
    this.supplierId,
    this.sourceProductId,
    this.sourceProduct,
  });

  final String id;
  final String name;
  final String unit;
  final int stockQty;
  final int minStockQty;
  final int costCents;
  final bool isActive;
  final String? supplierId;
  final String? sourceProductId;
  final RawMaterialSourceProduct? sourceProduct;

  factory RawMaterial.fromJson(Map<String, dynamic> json) {
    return RawMaterial(
      id: json['id'] as String,
      name: json['name'] as String,
      unit: json['unit'] as String,
      stockQty: json['stock_qty'] as int,
      minStockQty: json['min_stock_qty'] as int,
      costCents: json['cost_cents'] as int,
      isActive: json['is_active'] as bool,
      supplierId: json['supplier_id'] as String?,
      sourceProductId: json['source_product_id'] as String?,
      sourceProduct: json['source_product'] != null
          ? RawMaterialSourceProduct.fromJson(
              json['source_product'] as Map<String, dynamic>,
            )
          : null,
    );
  }
}

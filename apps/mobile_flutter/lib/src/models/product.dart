class ProductIngredient {
  ProductIngredient({
    required this.rawMaterialId,
    required this.quantity,
    required this.unit,
    this.id,
  });

  final String? id;
  final String rawMaterialId;
  final int quantity;
  final String unit;

  factory ProductIngredient.fromJson(Map<String, dynamic> json) {
    return ProductIngredient(
      id: json['id'] as String?,
      rawMaterialId: json['raw_material_id'] as String,
      quantity: json['quantity'] as int,
      unit: json['unit'] as String,
    );
  }

  Map<String, dynamic> toPayload() {
    return {
      'raw_material_id': rawMaterialId,
      'quantity': quantity,
      'unit': unit,
    };
  }
}

class Product {
  Product({
    required this.id,
    required this.kind,
    required this.name,
    required this.category,
    required this.description,
    required this.priceCents,
    this.durationMinutes,
    required this.isActive,
    required this.featured,
    required this.stockQty,
    required this.minStockQty,
    required this.defaultWorkflowTemplate,
    required this.imageUrls,
    required this.videoUrls,
    this.ingredients = const [],
    this.ownerEmail,
    this.businessId,
    this.businessName,
    this.currency = 'BRL',
    this.availableStockQty = 0,
    this.reservedStockQty = 0,
  });

  final String id;
  final String kind;
  final String name;
  final String? category;
  final String? description;
  final int priceCents;
  final int? durationMinutes;
  final bool isActive;
  final bool featured;
  final int stockQty;
  final int minStockQty;
  final List<Map<String, dynamic>> defaultWorkflowTemplate;
  final List<String> imageUrls;
  final List<String> videoUrls;
  final List<ProductIngredient> ingredients;
  final String? ownerEmail;
  final String? businessId;
  final String? businessName;
  final String currency;
  final int availableStockQty;
  final int reservedStockQty;

  factory Product.fromJson(Map<String, dynamic> json) {
    final template = (json['default_workflow_template'] as List<dynamic>? ?? [])
        .map((item) => Map<String, dynamic>.from(item as Map))
        .toList();
    return Product(
      id: json['id'] as String,
      kind: json['kind'] as String,
      name: json['name'] as String,
      category: json['category'] as String?,
      description: json['description'] as String?,
      priceCents: json['price_cents'] as int,
      durationMinutes: json['duration_minutes'] as int?,
      isActive: json['is_active'] as bool,
      featured: json['featured'] as bool? ?? false,
      stockQty: json['stock_qty'] as int? ?? 0,
      minStockQty: json['min_stock_qty'] as int? ?? 0,
      defaultWorkflowTemplate: template,
      imageUrls: (json['image_urls'] as List<dynamic>? ?? [])
          .map((item) => item.toString())
          .toList(),
      videoUrls: (json['video_urls'] as List<dynamic>? ?? [])
          .map((item) => item.toString())
          .toList(),
      ingredients: (json['ingredients'] as List<dynamic>? ?? [])
          .map(
            (item) => ProductIngredient.fromJson(item as Map<String, dynamic>),
          )
          .toList(),
      ownerEmail: json['owner_email'] as String?,
      businessId: json['business_id'] as String?,
      businessName: json['business_name'] as String?,
      currency: json['currency'] as String? ?? 'BRL',
      availableStockQty: json['available_stock_qty'] as int? ?? 0,
      reservedStockQty: json['reserved_stock_qty'] as int? ?? 0,
    );
  }
}

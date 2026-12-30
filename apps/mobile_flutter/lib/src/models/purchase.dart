import 'package:falapramim/src/models/purchase_attachment.dart';
import 'package:falapramim/src/models/supplier.dart';

class PurchaseItem {
  PurchaseItem({
    required this.id,
    required this.rawMaterialId,
    required this.quantity,
    required this.unitCostCents,
  });

  final String id;
  final String rawMaterialId;
  final int quantity;
  final int unitCostCents;

  factory PurchaseItem.fromJson(Map<String, dynamic> json) {
    return PurchaseItem(
      id: json['id'] as String,
      rawMaterialId: json['raw_material_id'] as String,
      quantity: json['quantity'] as int,
      unitCostCents: json['unit_cost_cents'] as int,
    );
  }
}

class Purchase {
  Purchase({
    required this.id,
    required this.supplierName,
    required this.status,
    required this.totalCents,
    required this.createdAt,
    required this.items,
    this.supplier,
    this.attachments = const [],
  });

  final String id;
  final String supplierName;
  final String status;
  final int totalCents;
  final DateTime createdAt;
  final List<PurchaseItem> items;
  final Supplier? supplier;
  final List<PurchaseAttachment> attachments;

  factory Purchase.fromJson(Map<String, dynamic> json) {
    return Purchase(
      id: json['id'] as String,
      supplierName: json['supplier_name'] as String,
      status: json['status'] as String,
      totalCents: json['total_cents'] as int,
      createdAt: DateTime.parse(json['created_at'] as String),
      items: (json['items'] as List<dynamic>)
          .map((item) => PurchaseItem.fromJson(item as Map<String, dynamic>))
          .toList(),
      supplier: json['supplier'] != null
          ? Supplier.fromJson(json['supplier'] as Map<String, dynamic>)
          : null,
      attachments: (json['attachments'] as List<dynamic>? ?? [])
          .map((item) => PurchaseAttachment.fromJson(item as Map<String, dynamic>))
          .toList(),
    );
  }
}


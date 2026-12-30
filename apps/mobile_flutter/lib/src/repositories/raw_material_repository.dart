import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/raw_material.dart';

class RawMaterialRepository {
  RawMaterialRepository(this._client);

  final ApiClient _client;

  Future<List<RawMaterial>> list() async {
    final response = await _client.get('/raw-materials');
    final data = response as List<dynamic>;
    return data
        .map((item) => RawMaterial.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<RawMaterial> create({
    required String name,
    required String unit,
    required int stockQty,
    required int minStockQty,
    required int costCents,
    required bool isActive,
    String? supplierId,
    String? sourceProductId,
  }) async {
    final response = await _client.post('/raw-materials', {
      'name': name,
      'unit': unit,
      'stock_qty': stockQty,
      'min_stock_qty': minStockQty,
      'cost_cents': costCents,
      'is_active': isActive,
      if (supplierId != null) 'supplier_id': supplierId,
      if (sourceProductId != null) 'source_product_id': sourceProductId,
    });
    return RawMaterial.fromJson(response as Map<String, dynamic>);
  }

  Future<RawMaterial> update({
    required String id,
    required String name,
    required String unit,
    required int stockQty,
    required int minStockQty,
    required int costCents,
    required bool isActive,
    String? supplierId,
    String? sourceProductId,
  }) async {
    final response = await _client.put('/raw-materials/$id', {
      'name': name,
      'unit': unit,
      'stock_qty': stockQty,
      'min_stock_qty': minStockQty,
      'cost_cents': costCents,
      'is_active': isActive,
      if (supplierId != null) 'supplier_id': supplierId,
      if (sourceProductId != null) 'source_product_id': sourceProductId,
    });
    return RawMaterial.fromJson(response as Map<String, dynamic>);
  }

  Future<void> delete(String id) async {
    await _client.delete('/raw-materials/$id');
  }
}


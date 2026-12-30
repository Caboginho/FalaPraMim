import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/product.dart';

class ProductRepository {
  ProductRepository(this._client);

  final ApiClient _client;

  Future<List<Product>> getProducts({
    String? kind,
    bool? isActive,
    String? search,
  }) async {
    final query = <String, String>{};
    if (kind != null) {
      query['kind'] = kind;
    }
    if (isActive != null) {
      query['is_active'] = isActive.toString();
    }
    if (search != null && search.isNotEmpty) {
      query['q'] = search;
    }
    final response = await _client.get('/products', query: query);
    final data = response as List<dynamic>;
    return data
        .map((item) => Product.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<List<Product>> getMyProducts() async {
    final response = await _client.get('/products/mine');
    final data = response as List<dynamic>;
    return data
        .map((item) => Product.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<Product> createProduct({
    required String kind,
    required String name,
    required int priceCents,
    required bool isActive,
    int? durationMinutes,
    String? category,
    bool? featured,
    int? stockQty,
    int? minStockQty,
    List<Map<String, dynamic>>? workflowTemplate,
    List<String>? imageUrls,
    List<String>? videoUrls,
    List<Map<String, dynamic>>? ingredients,
  }) async {
    final response = await _client.post('/products', {
      'kind': kind,
      'name': name,
      'category': category,
      'description': null,
      'price_cents': priceCents,
      'duration_minutes': kind == 'service' ? durationMinutes ?? 60 : null,
      'is_active': isActive,
      'featured': featured ?? false,
      'stock_qty': stockQty ?? 0,
      'min_stock_qty': minStockQty ?? 0,
      'image_urls': imageUrls ?? [],
      'video_urls': videoUrls ?? [],
      'ingredients': ingredients ?? [],
      'default_workflow_template':
          workflowTemplate ??
          [
            {'title': 'Producao', 'stage': 10},
            {'title': 'Embalagem', 'stage': 20},
            {'title': 'Entrega/Retirada', 'stage': 30},
          ],
    });
    return Product.fromJson(response as Map<String, dynamic>);
  }

  Future<Product> updateProduct({
    required String id,
    required String name,
    required int priceCents,
    required bool isActive,
    required String kind,
    int? durationMinutes,
    String? category,
    bool? featured,
    int? stockQty,
    int? minStockQty,
    List<Map<String, dynamic>>? workflowTemplate,
    List<String>? imageUrls,
    List<String>? videoUrls,
    List<Map<String, dynamic>>? ingredients,
  }) async {
    final payload = {
      'kind': kind,
      'name': name,
      'category': category,
      'price_cents': priceCents,
      'is_active': isActive,
      'duration_minutes': kind == 'service' ? durationMinutes ?? 60 : null,
    };
    if (featured != null) {
      payload['featured'] = featured;
    }
    if (stockQty != null) {
      payload['stock_qty'] = stockQty;
    }
    if (minStockQty != null) {
      payload['min_stock_qty'] = minStockQty;
    }
    if (imageUrls != null) {
      payload['image_urls'] = imageUrls;
    }
    if (videoUrls != null) {
      payload['video_urls'] = videoUrls;
    }
    if (workflowTemplate != null) {
      payload['default_workflow_template'] = workflowTemplate;
    }
    if (ingredients != null) {
      payload['ingredients'] = ingredients;
    }
    final response = await _client.put('/products/$id', payload);
    return Product.fromJson(response as Map<String, dynamic>);
  }

  Future<void> deleteProduct(String id) async {
    await _client.delete('/products/$id');
  }
}

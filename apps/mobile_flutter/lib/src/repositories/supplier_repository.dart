import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/supplier.dart';

class SupplierRepository {
  SupplierRepository(this._client);

  final ApiClient _client;

  Future<List<Supplier>> list() async {
    final response = await _client.get('/suppliers');
    final data = response as List<dynamic>;
    return data
        .map((item) => Supplier.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<List<PlatformVendor>> listPlatformVendors() async {
    final response = await _client.get('/suppliers/platform');
    final data = response as List<dynamic>;
    return data
        .map((item) => PlatformVendor.fromJson(item as Map<String, dynamic>))
        .toList();
  }
}


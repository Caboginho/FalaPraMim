import 'dart:convert';

import 'package:file_picker/file_picker.dart';
import 'package:http/http.dart' as http;

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/purchase.dart';
import 'package:falapramim/src/models/purchase_attachment.dart';

class PurchaseRepository {
  PurchaseRepository(this._client);

  final ApiClient _client;

  Future<List<Purchase>> list() async {
    final response = await _client.get('/purchases');
    final data = response as List<dynamic>;
    return data
        .map((item) => Purchase.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<Purchase> create({
    String? supplierId,
    Map<String, dynamic>? supplier,
    required List<Map<String, dynamic>> items,
  }) async {
    final payload = {
      'items': items,
      if (supplierId != null) 'supplier_id': supplierId,
      if (supplier != null) 'supplier': supplier,
    };
    final response = await _client.post('/purchases', payload);
    return Purchase.fromJson(response as Map<String, dynamic>);
  }

  Future<Purchase> updateStatus({
    required String id,
    required String status,
  }) async {
    final response = await _client.patch('/purchases/$id/status', {
      'status': status,
    });
    return Purchase.fromJson(response as Map<String, dynamic>);
  }

  Future<PurchaseAttachment> uploadAttachment({
    required String purchaseId,
    required PlatformFile file,
  }) async {
    final uri = Uri.parse('${_client.baseUrl}/purchases/$purchaseId/attachments');
    final request = http.MultipartRequest('POST', uri);
    request.headers.addAll(_client.authHeaders(includeJson: false));
    request.files.add(
      http.MultipartFile.fromBytes(
        'file',
        await file.readAsBytes(),
        filename: file.name,
      ),
    );
    final response = await request.send();
    final body = await response.stream.bytesToString();
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException('Request failed (${response.statusCode})');
    }
    final data = jsonDecode(body) as Map<String, dynamic>;
    return PurchaseAttachment.fromJson(data);
  }
}


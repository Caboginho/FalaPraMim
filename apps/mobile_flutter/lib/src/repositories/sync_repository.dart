import 'package:falapramim/src/core/api_client.dart';

class SyncRepository {
  SyncRepository(this._client);

  final ApiClient _client;

  Future<Map<String, dynamic>> getStatus() async {
    final response = await _client.get('/sync/status');
    return Map<String, dynamic>.from(response as Map);
  }
}


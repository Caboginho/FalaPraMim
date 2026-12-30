import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/admin_dashboard.dart';

class AdminRepository {
  AdminRepository(this._client);

  final ApiClient _client;

  Future<AdminDashboard> getDashboard({
    String period = 'month',
    bool accumulated = false,
    DateTime? startDate,
    DateTime? endDate,
    String? region,
  }) async {
    final query = <String, String>{
      'period': period,
      'accumulated': accumulated.toString(),
    };
    if (startDate != null) {
      query['start_date'] = startDate.toIso8601String().split('T').first;
    }
    if (endDate != null) {
      query['end_date'] = endDate.toIso8601String().split('T').first;
    }
    if (region != null && region.isNotEmpty) {
      query['region'] = region;
    }
    final response = await _client.get('/admin/dashboard', query: query);
    return AdminDashboard.fromJson(response as Map<String, dynamic>);
  }
}


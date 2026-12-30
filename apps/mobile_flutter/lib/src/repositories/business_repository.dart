import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/business.dart';
import 'package:falapramim/src/models/delivery_quote.dart';
import 'package:falapramim/src/models/service_scheduling.dart';

class BusinessRepository {
  BusinessRepository(this._client);

  final ApiClient _client;

  Future<List<Business>> listMine() async {
    final response = await _client.get('/businesses');
    return (response as List<dynamic>)
        .map((item) => Business.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<Business> create({
    required String publicName,
    String? legalName,
    String taxCountry = 'BR',
    String timezone = 'America/Bahia',
    String defaultCurrency = 'BRL',
  }) async {
    final response = await _client.post('/businesses', {
      'public_name': publicName,
      'legal_name': legalName,
      'tax_country': taxCountry,
      'timezone': timezone,
      'default_currency': defaultCurrency,
    });
    return Business.fromJson(response as Map<String, dynamic>);
  }

  Future<void> updateLogistics({
    required String businessId,
    required double? latitude,
    required double? longitude,
    required int deliveryBaseCents,
    required int deliveryPerKmCents,
    required double deliveryRoadFactor,
    required double deliveryAverageSpeedKmh,
  }) async {
    await _client.put('/businesses/$businessId/logistics', {
      'latitude': latitude,
      'longitude': longitude,
      'delivery_base_cents': deliveryBaseCents,
      'delivery_per_km_cents': deliveryPerKmCents,
      'delivery_road_factor': deliveryRoadFactor,
      'delivery_average_speed_kmh': deliveryAverageSpeedKmh,
    });
  }

  Future<DeliveryQuote> quoteDelivery({
    required String businessId,
    required double latitude,
    required double longitude,
  }) async {
    final response = await _client.post(
      '/businesses/$businessId/delivery-quote',
      {'latitude': latitude, 'longitude': longitude},
    );
    return DeliveryQuote.fromJson(response as Map<String, dynamic>);
  }

  Future<List<ServiceHoursRule>> getServiceHours(String businessId) async {
    final response = await _client.get('/businesses/$businessId/service-hours');
    return (response as List<dynamic>)
        .map((item) => ServiceHoursRule.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<List<ServiceHoursRule>> replaceServiceHours({
    required String businessId,
    required List<ServiceHoursRule> days,
  }) async {
    final response = await _client.put(
      '/businesses/$businessId/service-hours',
      {'days': days.map((day) => day.toPayload()).toList()},
    );
    return (response as List<dynamic>)
        .map((item) => ServiceHoursRule.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<List<BusinessMember>> listMembers(String businessId) async {
    final response = await _client.get('/businesses/$businessId/members');
    return (response as List<dynamic>)
        .map((item) => BusinessMember.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<BusinessMember> invite({
    required String businessId,
    required String email,
    required String role,
  }) async {
    final response = await _client.post('/businesses/$businessId/members', {
      'email': email,
      'role': role,
    });
    return BusinessMember.fromJson(response as Map<String, dynamic>);
  }

  Future<void> accept({
    required String businessId,
    required String membershipId,
  }) async {
    await _client.post(
      '/businesses/$businessId/members/$membershipId/accept',
      const <String, dynamic>{},
    );
  }

  Future<BusinessMember> updateMember({
    required String businessId,
    required String memberId,
    String? role,
    String? status,
  }) async {
    final response = await _client.patch(
      '/businesses/$businessId/members/$memberId',
      {if (role != null) 'role': role, if (status != null) 'status': status},
    );
    return BusinessMember.fromJson(response as Map<String, dynamic>);
  }
}

import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/delivery.dart';
import 'package:falapramim/src/models/order.dart';
import 'package:falapramim/src/models/service_scheduling.dart';

class OrderRepository {
  OrderRepository(this._client);

  final ApiClient _client;

  Future<Order> createOrder(
    List<Map<String, dynamic>> items, {
    required String deliveryMethod,
    required String paymentPlan,
    String? shippingAddress,
    double? shippingLatitude,
    double? shippingLongitude,
    DateTime? appointmentStartAt,
    required String idempotencyKey,
  }) async {
    final response = await _client.post(
      '/orders',
      {
        'items': items,
        'delivery_method': deliveryMethod,
        'payment_plan': paymentPlan,
        if (shippingAddress != null && shippingAddress.isNotEmpty)
          'shipping_address': shippingAddress,
        if (shippingLatitude != null) 'shipping_latitude': shippingLatitude,
        if (shippingLongitude != null) 'shipping_longitude': shippingLongitude,
        if (appointmentStartAt != null)
          'appointment_start_at': appointmentStartAt.toUtc().toIso8601String(),
      },
      extraHeaders: {'Idempotency-Key': idempotencyKey},
    );
    return Order.fromJson(response as Map<String, dynamic>);
  }

  Future<List<ServiceSlot>> getAvailableServiceSlots({
    required String businessId,
    required DateTime date,
    required List<Map<String, dynamic>> items,
  }) async {
    final day =
        '${date.year.toString().padLeft(4, '0')}-'
        '${date.month.toString().padLeft(2, '0')}-'
        '${date.day.toString().padLeft(2, '0')}';
    final response = await _client.post(
      '/businesses/$businessId/available-service-slots',
      {'date': day, 'items': items},
    );
    return (response as List<dynamic>)
        .map((item) => ServiceSlot.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<List<Order>> getMyOrders() async {
    final response = await _client.get('/orders/my');
    final data = response as List<dynamic>;
    return data
        .map((item) => Order.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<Order> getOrderDetail(String orderId) async {
    final response = await _client.get('/orders/$orderId');
    return Order.fromJson(response as Map<String, dynamic>);
  }

  Future<Order> cancelOrder(String orderId) async {
    final response = await _client.post('/orders/$orderId/cancel', {});
    return Order.fromJson(response as Map<String, dynamic>);
  }

  Future<List<Order>> getAllOrders({String? status}) async {
    final query = <String, String>{};
    if (status != null && status.isNotEmpty) {
      query['status'] = status;
    }
    final response = await _client.get(
      '/orders',
      query: query.isEmpty ? null : query,
    );
    final data = response as List<dynamic>;
    return data
        .map((item) => Order.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<Order> updateOrderStatus(String orderId, String status) async {
    final response = await _client.patch('/orders/$orderId/status', {
      'status': status,
    });
    return Order.fromJson(response as Map<String, dynamic>);
  }

  Future<void> updateTaskStatus(String taskId, String status) async {
    await _client.patch('/tasks/$taskId/status', {'status': status});
  }

  Future<Delivery> assignCourier({
    required String orderId,
    required String courierUserId,
  }) async {
    final response = await _client.post('/orders/$orderId/delivery/assign', {
      'courier_user_id': courierUserId,
    });
    return Delivery.fromJson(response as Map<String, dynamic>);
  }

  Future<Delivery> dispatchDelivery(String orderId) async {
    final response = await _client.post(
      '/orders/$orderId/delivery/dispatch',
      const <String, dynamic>{},
    );
    return Delivery.fromJson(response as Map<String, dynamic>);
  }

  Future<List<Delivery>> getAvailableDeliveries(String businessId) async {
    final response = await _client.get(
      '/deliveries/available',
      query: {'business_id': businessId},
    );
    return (response as List<dynamic>)
        .map((item) => Delivery.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<Delivery> acceptDelivery(String deliveryId) async {
    final response = await _client.post(
      '/deliveries/$deliveryId/accept',
      const <String, dynamic>{},
    );
    return Delivery.fromJson(response as Map<String, dynamic>);
  }

  Future<List<Delivery>> getMyDeliveries() async {
    final response = await _client.get('/deliveries/mine');
    return (response as List<dynamic>)
        .map((item) => Delivery.fromJson(item as Map<String, dynamic>))
        .toList();
  }

  Future<Delivery> updateDeliveryStatus({
    required String deliveryId,
    required String status,
    String? note,
  }) async {
    final response = await _client.patch('/deliveries/$deliveryId/status', {
      'status': status,
      if (note != null && note.isNotEmpty) 'note': note,
    });
    return Delivery.fromJson(response as Map<String, dynamic>);
  }

  Future<Delivery> updateDeliveryLocation({
    required String deliveryId,
    required double latitude,
    required double longitude,
    required double accuracyMeters,
  }) async {
    final response = await _client.put('/deliveries/$deliveryId/location', {
      'latitude': latitude,
      'longitude': longitude,
      'accuracy_meters': accuracyMeters,
      'consent_confirmed': true,
    });
    return Delivery.fromJson(response as Map<String, dynamic>);
  }
}

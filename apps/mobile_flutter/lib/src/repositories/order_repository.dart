import 'package:falapramim/src/core/api_client.dart';
import 'package:falapramim/src/models/order.dart';

class OrderRepository {
  OrderRepository(this._client);

  final ApiClient _client;

  Future<Order> createOrder(
    List<Map<String, dynamic>> items, {
    required String deliveryMethod,
    required String paymentPlan,
    String? shippingAddress,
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
      },
      extraHeaders: {'Idempotency-Key': idempotencyKey},
    );
    return Order.fromJson(response as Map<String, dynamic>);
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
}

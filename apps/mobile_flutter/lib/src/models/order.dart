import 'package:falapramim/src/models/order_item.dart';
import 'package:falapramim/src/models/task.dart';
import 'package:falapramim/src/models/service_scheduling.dart';
import 'package:falapramim/src/models/delivery.dart';

class Schedule {
  Schedule({required this.id, required this.tasks});

  final String id;
  final List<Task> tasks;

  factory Schedule.fromJson(Map<String, dynamic> json) {
    final tasksJson = (json['tasks'] as List<dynamic>? ?? [])
        .map((task) => Task.fromJson(task as Map<String, dynamic>))
        .toList();
    return Schedule(id: json['id'] as String, tasks: tasksJson);
  }
}

class Order {
  Order({
    required this.id,
    required this.status,
    required this.totalCents,
    required this.createdAt,
    required this.updatedAt,
    this.businessId,
    this.currency = 'BRL',
    this.deliveryMethod,
    this.paymentPlan,
    this.shippingAddress,
    this.userId,
    this.items,
    this.schedule,
    this.appointment,
    this.delivery,
  });

  final String id;
  final String status;
  final int totalCents;
  final DateTime createdAt;
  final DateTime updatedAt;
  final String? businessId;
  final String currency;
  final String? deliveryMethod;
  final String? paymentPlan;
  final String? shippingAddress;
  final String? userId;
  final List<OrderItem>? items;
  final Schedule? schedule;
  final ServiceAppointment? appointment;
  final Delivery? delivery;

  factory Order.fromJson(Map<String, dynamic> json) {
    return Order(
      id: json['id'] as String,
      status: json['status'] as String,
      totalCents: json['total_cents'] as int,
      createdAt: DateTime.parse(json['created_at'] as String),
      updatedAt: DateTime.parse(json['updated_at'] as String),
      businessId: json['business_id'] as String?,
      currency: json['currency'] as String? ?? 'BRL',
      deliveryMethod: json['delivery_method'] as String?,
      paymentPlan: json['payment_plan'] as String?,
      shippingAddress: json['shipping_address'] as String?,
      userId: json['user_id'] as String?,
      items: (json['items'] as List<dynamic>?)
          ?.map((item) => OrderItem.fromJson(item as Map<String, dynamic>))
          .toList(),
      schedule: json['schedule'] != null
          ? Schedule.fromJson(json['schedule'] as Map<String, dynamic>)
          : null,
      appointment: json['appointment'] != null
          ? ServiceAppointment.fromJson(
              json['appointment'] as Map<String, dynamic>,
            )
          : null,
      delivery: json['delivery'] != null
          ? Delivery.fromJson(json['delivery'] as Map<String, dynamic>)
          : null,
    );
  }
}

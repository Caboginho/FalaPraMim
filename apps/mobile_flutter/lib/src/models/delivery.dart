class DeliveryEvent {
  const DeliveryEvent({
    required this.status,
    required this.createdAt,
    this.note,
  });

  final String status;
  final DateTime createdAt;
  final String? note;

  factory DeliveryEvent.fromJson(Map<String, dynamic> json) {
    return DeliveryEvent(
      status: json['status'] as String,
      createdAt: DateTime.parse(json['created_at'] as String),
      note: json['note'] as String?,
    );
  }
}

class Delivery {
  const Delivery({
    required this.id,
    required this.orderId,
    required this.businessId,
    required this.status,
    required this.events,
    this.courierUserId,
    this.currentLatitude,
    this.currentLongitude,
    this.locationAccuracyMeters,
    this.locationUpdatedAt,
    this.dispatchedAt,
    this.distanceKm,
    this.feeCents = 0,
    this.etaMinutes,
    this.routeGeometry,
    this.routingSource = 'pending',
    this.shippingAddress,
    this.businessName,
  });

  final String id;
  final String orderId;
  final String businessId;
  final String status;
  final String? courierUserId;
  final double? currentLatitude;
  final double? currentLongitude;
  final double? locationAccuracyMeters;
  final DateTime? locationUpdatedAt;
  final DateTime? dispatchedAt;
  final double? distanceKm;
  final int feeCents;
  final int? etaMinutes;
  final String? routeGeometry;
  final String routingSource;
  final String? shippingAddress;
  final String? businessName;
  final List<DeliveryEvent> events;

  bool get hasCurrentLocation =>
      currentLatitude != null && currentLongitude != null;

  factory Delivery.fromJson(Map<String, dynamic> json) {
    final eventRows = (json['events'] as List<dynamic>? ?? [])
        .map((event) => DeliveryEvent.fromJson(event as Map<String, dynamic>))
        .toList();
    final latitude = json['current_latitude'];
    final longitude = json['current_longitude'];
    final accuracy = json['location_accuracy_meters'];
    final updatedAt = json['location_updated_at'];
    final dispatchedAt = json['dispatched_at'];
    final distance = json['distance_km'];
    final fee = json['fee_cents'];
    final eta = json['eta_minutes'];
    return Delivery(
      id: json['id'] as String,
      orderId: json['order_id'] as String,
      businessId: json['business_id'] as String,
      status: json['status'] as String,
      courierUserId: json['courier_user_id'] as String?,
      currentLatitude: (latitude as num?)?.toDouble(),
      currentLongitude: (longitude as num?)?.toDouble(),
      locationAccuracyMeters: (accuracy as num?)?.toDouble(),
      locationUpdatedAt: updatedAt is String ? DateTime.parse(updatedAt) : null,
      dispatchedAt: dispatchedAt is String
          ? DateTime.parse(dispatchedAt)
          : null,
      distanceKm: (distance as num?)?.toDouble(),
      feeCents: (fee as num?)?.toInt() ?? 0,
      etaMinutes: (eta as num?)?.toInt(),
      routeGeometry: json['route_geometry'] as String?,
      routingSource: json['routing_source'] as String? ?? 'pending',
      shippingAddress: json['shipping_address'] as String?,
      businessName: json['business_name'] as String?,
      events: eventRows,
    );
  }
}

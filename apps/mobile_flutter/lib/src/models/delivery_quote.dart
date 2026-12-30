class DeliveryQuote {
  const DeliveryQuote({
    required this.businessId,
    required this.currency,
    required this.distanceKm,
    required this.feeCents,
    required this.etaMinutes,
    required this.routeGeometry,
    required this.routingSource,
  });

  final String businessId;
  final String currency;
  final double distanceKm;
  final int feeCents;
  final int etaMinutes;
  final List<List<double>> routeGeometry;
  final String routingSource;

  factory DeliveryQuote.fromJson(Map<String, dynamic> json) {
    return DeliveryQuote(
      businessId: json['business_id'] as String,
      currency: json['currency'] as String,
      distanceKm: (json['distance_km'] as num).toDouble(),
      feeCents: (json['fee_cents'] as num).toInt(),
      etaMinutes: (json['eta_minutes'] as num).toInt(),
      routeGeometry: (json['route_geometry'] as List<dynamic>? ?? const [])
          .map(
            (point) => (point as List<dynamic>)
                .map((coordinate) => (coordinate as num).toDouble())
                .toList(),
          )
          .toList(),
      routingSource: json['routing_source'] as String,
    );
  }
}

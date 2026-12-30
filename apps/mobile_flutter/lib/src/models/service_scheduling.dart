class ServiceSlot {
  const ServiceSlot({
    required this.startsAt,
    required this.endsAt,
    required this.timezone,
    required this.localStartAt,
  });

  final DateTime startsAt;
  final DateTime endsAt;
  final String timezone;
  final String localStartAt;

  String get localTime =>
      localStartAt.length >= 16 ? localStartAt.substring(11, 16) : localStartAt;

  factory ServiceSlot.fromJson(Map<String, dynamic> json) {
    return ServiceSlot(
      startsAt: DateTime.parse(json['starts_at'] as String),
      endsAt: DateTime.parse(json['ends_at'] as String),
      timezone: json['timezone'] as String,
      localStartAt: json['local_start_at'] as String,
    );
  }
}

class ServiceAppointment {
  const ServiceAppointment({
    required this.id,
    required this.productId,
    required this.startsAt,
    required this.endsAt,
    required this.timezone,
    required this.status,
    required this.localStartAt,
  });

  final String id;
  final String productId;
  final DateTime startsAt;
  final DateTime endsAt;
  final String timezone;
  final String status;
  final String localStartAt;

  String get localTime =>
      localStartAt.length >= 16 ? localStartAt.substring(11, 16) : localStartAt;

  factory ServiceAppointment.fromJson(Map<String, dynamic> json) {
    return ServiceAppointment(
      id: json['id'] as String,
      productId: json['product_id'] as String,
      startsAt: DateTime.parse(json['starts_at'] as String),
      endsAt: DateTime.parse(json['ends_at'] as String),
      timezone: json['timezone'] as String,
      status: json['status'] as String,
      localStartAt: json['local_start_at'] as String,
    );
  }
}

class ServiceHoursRule {
  const ServiceHoursRule({
    required this.weekday,
    required this.opensMinute,
    required this.closesMinute,
    this.id,
  });

  final String? id;
  final int weekday;
  final int opensMinute;
  final int closesMinute;

  factory ServiceHoursRule.fromJson(Map<String, dynamic> json) {
    return ServiceHoursRule(
      id: json['id'] as String?,
      weekday: json['weekday'] as int,
      opensMinute: json['opens_minute'] as int,
      closesMinute: json['closes_minute'] as int,
    );
  }

  Map<String, int> toPayload() => {
    'weekday': weekday,
    'opens_minute': opensMinute,
    'closes_minute': closesMinute,
  };
}

import 'package:flutter_test/flutter_test.dart';

import 'package:falapramim/src/models/delivery.dart';

void main() {
  test('parses the latest GPS point and delivery event timeline', () {
    final delivery = Delivery.fromJson({
      'id': 'delivery-1',
      'order_id': 'order-1',
      'business_id': 'business-1',
      'courier_user_id': 'courier-1',
      'status': 'IN_TRANSIT',
      'current_latitude': -14.79,
      'current_longitude': -39.04,
      'location_accuracy_meters': 18,
      'location_updated_at': '2026-12-30T21:00:00Z',
      'events': [
        {
          'id': 'event-1',
          'status': 'PICKED_UP',
          'note': null,
          'created_at': '2026-12-30T20:50:00Z',
        },
      ],
    });

    expect(delivery.hasCurrentLocation, isTrue);
    expect(delivery.currentLatitude, -14.79);
    expect(delivery.currentLongitude, -39.04);
    expect(delivery.locationAccuracyMeters, 18);
    expect(delivery.events.single.status, 'PICKED_UP');
  });

  test('handles a completed delivery with no retained GPS point', () {
    final delivery = Delivery.fromJson({
      'id': 'delivery-1',
      'order_id': 'order-1',
      'business_id': 'business-1',
      'courier_user_id': null,
      'status': 'DELIVERED',
      'current_latitude': null,
      'current_longitude': null,
      'location_accuracy_meters': null,
      'location_updated_at': null,
      'events': [],
    });

    expect(delivery.hasCurrentLocation, isFalse);
    expect(delivery.events, isEmpty);
  });
}

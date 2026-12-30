import 'package:flutter_test/flutter_test.dart';

import 'package:falapramim/src/core/ui_helpers.dart';

void main() {
  group('parseCurrencyInputToCents', () {
    test('parses Brazilian decimal and thousands separators', () {
      expect(parseCurrencyInputToCents('19,90'), 1990);
      expect(parseCurrencyInputToCents('1.234,56'), 123456);
      expect(parseCurrencyInputToCents('19.90'), 1990);
    });

    test('rejects missing, malformed, or excessive precision', () {
      expect(parseCurrencyInputToCents(''), isNull);
      expect(parseCurrencyInputToCents('19,999'), isNull);
      expect(parseCurrencyInputToCents('-1,00'), isNull);
      expect(parseCurrencyInputToCents('R\$ 19,90'), isNull);
    });
  });
}

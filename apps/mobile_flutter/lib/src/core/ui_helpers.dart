import 'package:flutter/material.dart';

// Small UI helpers shared across screens to keep feedback and formatting consistent.
String formatCurrency(int cents, {String currency = 'BRL'}) {
  final value = cents / 100.0;
  final formatted = value.toStringAsFixed(2).replaceAll('.', ',');
  if (currency == 'BRL') return 'R\$ $formatted';
  return '$currency $formatted';
}

int? parseCurrencyInputToCents(String input) {
  final raw = input.trim().replaceAll(RegExp(r'\s+'), '');
  if (raw.isEmpty) return null;

  final normalized = raw.contains(',') && raw.contains('.')
      ? raw.replaceAll('.', '').replaceAll(',', '.')
      : raw.replaceAll(',', '.');
  if (!RegExp(r'^\d+(?:\.\d{1,2})?$').hasMatch(normalized)) return null;

  final parts = normalized.split('.');
  final units = BigInt.tryParse(parts.first);
  final fractional = parts.length == 2
      ? BigInt.tryParse(parts.last.padRight(2, '0'))
      : BigInt.zero;
  if (units == null || fractional == null) return null;

  final cents = units * BigInt.from(100) + fractional;
  if (cents > BigInt.from(9007199254740991)) return null;
  return cents.toInt();
}

void showMessage(BuildContext context, String message) {
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
}

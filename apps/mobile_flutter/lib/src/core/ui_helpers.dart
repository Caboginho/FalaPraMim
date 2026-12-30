import 'package:flutter/material.dart';

// Small UI helpers shared across screens to keep feedback and formatting consistent.
String formatCurrency(int cents, {String currency = 'BRL'}) {
  final value = cents / 100.0;
  final formatted = value.toStringAsFixed(2).replaceAll('.', ',');
  if (currency == 'BRL') return 'R\$ $formatted';
  return '$currency $formatted';
}

void showMessage(BuildContext context, String message) {
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
}

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:falapramim/src/features/admin/admin_products_screen.dart';

void main() {
  testWidgets('product form shows required price and unit basis', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: Center(
            child: ProductEditorDialog(materials: [], currency: 'BRL'),
          ),
        ),
      ),
    );

    final priceField = find.byWidgetPredicate(
      (widget) =>
          widget is TextField && widget.decoration?.labelText == 'Preço *',
    );

    expect(priceField, findsOneWidget);
    expect(tester.widget<TextField>(priceField).decoration?.prefixText, 'R\$ ');
    expect(find.text('Valor cobrado por unidade do produto.'), findsOneWidget);
  });

  testWidgets('service form explains that the price covers one appointment', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: Center(
            child: ProductEditorDialog(materials: [], currency: 'BRL'),
          ),
        ),
      ),
    );

    final typeField = find.byWidgetPredicate(
      (widget) =>
          widget is DropdownButtonFormField<String> &&
          widget.decoration.labelText == 'Tipo de oferta',
    );
    await tester.tap(typeField);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Serviço').last);
    await tester.pumpAndSettle();

    expect(
      find.text('Valor total por atendimento; não é preço por hora.'),
      findsOneWidget,
    );
    expect(find.text('Duração do atendimento'), findsOneWidget);
  });
}

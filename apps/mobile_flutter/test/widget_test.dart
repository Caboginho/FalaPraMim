import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:falapramim/src/app/app.dart';
import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/features/config/config_screen.dart';
import 'package:falapramim/src/features/auth/login_screen.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  GoogleFonts.config.allowRuntimeFetching = false;

  testWidgets('starts the FalaPraMim navigation', (tester) async {
    SharedPreferences.setMockInitialValues({});

    await tester.pumpWidget(const FalaPraMimApp());
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('FalaPraMim!'), findsOneWidget);
    expect(find.text('Catálogo'), findsOneWidget);
    expect(find.text('Carrinho'), findsOneWidget);
    expect(find.text('Config'), findsOneWidget);
    expect(find.byType(BottomNavigationBar), findsOneWidget);
  });

  testWidgets('uses desktop navigation on wide screens', (tester) async {
    SharedPreferences.setMockInitialValues({});
    tester.view.physicalSize = const Size(1440, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const FalaPraMimApp());
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.byType(NavigationRail), findsOneWidget);
    expect(find.byType(BottomNavigationBar), findsNothing);
    expect(find.text('FalaPraMim!'), findsOneWidget);
  });

  testWidgets('configuration opens the account form', (tester) async {
    SharedPreferences.setMockInitialValues({});

    await tester.pumpWidget(
      ChangeNotifierProvider(
        create: (_) => AppState(),
        child: const MaterialApp(home: Scaffold(body: ConfigScreen())),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    await tester.tap(find.text('Entrar ou criar conta'));
    await tester.pumpAndSettle();

    expect(find.byType(LoginScreen), findsOneWidget);
    expect(find.byType(TextFormField), findsNWidgets(2));
    expect(find.text('E-mail'), findsOneWidget);
    expect(find.text('Senha'), findsOneWidget);
    await tester.tap(find.text('Ainda não tenho conta: cadastrar'));
    await tester.pump();
    expect(find.byType(TextFormField), findsNWidgets(3));
    expect(find.text('Nome'), findsOneWidget);
    expect(find.text('Criar conta'), findsNWidgets(2));
  });
}

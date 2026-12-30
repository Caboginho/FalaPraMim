import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:provider/provider.dart';

import 'package:falapramim/src/core/app_state.dart';
import 'package:falapramim/src/features/home/home_screen.dart';

class FalaPraMimApp extends StatelessWidget {
  const FalaPraMimApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => AppState(),
      child: Consumer<AppState>(
        builder: (context, state, _) {
          return MaterialApp(
            title: 'FalaPraMim!',
            theme: _buildTheme(),
            home: _resolveHome(state),
          );
        },
      ),
    );
  }

  ThemeData _buildTheme() {
    const primaryTeal = Color(0xFF087E78);
    const primaryAmber = Color(0xFFFFC857);
    const secondaryTeal = Color(0xFF075E59);
    const background = Color(0xFFFFFFFF);
    const surface = Color(0xFFF5F5F5);

    final colorScheme = ColorScheme.fromSeed(
      seedColor: primaryTeal,
      primary: primaryTeal,
      secondary: primaryAmber,
      surface: surface,
      error: const Color(0xFFF44336),
    );

    const baseTextTheme = Typography.blackMountainView;
    final useGoogleFonts = kIsWeb ||
        defaultTargetPlatform == TargetPlatform.windows ||
        defaultTargetPlatform == TargetPlatform.macOS ||
        defaultTargetPlatform == TargetPlatform.linux;
    final bodyTextTheme = useGoogleFonts
        ? GoogleFonts.poppinsTextTheme(baseTextTheme)
        : baseTextTheme;
    final headingTextTheme = useGoogleFonts
        ? GoogleFonts.robotoTextTheme(baseTextTheme)
        : baseTextTheme;
    const inputBorderColor = Color(0xFFE0E0E0);

    return ThemeData(
      colorScheme: colorScheme,
      scaffoldBackgroundColor: background,
      useMaterial3: true,
      textTheme: bodyTextTheme.copyWith(
        displayLarge: headingTextTheme.displayLarge,
        displayMedium: headingTextTheme.displayMedium,
        displaySmall: headingTextTheme.displaySmall,
        headlineLarge: headingTextTheme.headlineLarge,
        headlineMedium: headingTextTheme.headlineMedium,
        headlineSmall: headingTextTheme.headlineSmall,
        titleLarge: headingTextTheme.titleLarge,
        titleMedium: headingTextTheme.titleMedium,
        titleSmall: headingTextTheme.titleSmall,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: background,
        foregroundColor: secondaryTeal,
        elevation: 1,
      ),
      cardTheme: CardThemeData(
        color: background,
        surfaceTintColor: background,
        elevation: 2,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: primaryTeal,
          foregroundColor: Colors.white,
          shape:
              RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: secondaryTeal,
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: surface,
        selectedColor: primaryAmber,
        labelStyle: bodyTextTheme.labelLarge ?? const TextStyle(),
      ),
      bottomNavigationBarTheme: const BottomNavigationBarThemeData(
        backgroundColor: background,
        selectedItemColor: Color(0xFF2B2B2B),
        unselectedItemColor: Color(0xFF5A5A5A),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        labelStyle: bodyTextTheme.labelLarge?.copyWith(color: secondaryTeal),
        hintStyle:
            bodyTextTheme.bodySmall?.copyWith(color: const Color(0xFF8C8C8C)),
        prefixIconColor: secondaryTeal,
        suffixIconColor: secondaryTeal,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: inputBorderColor),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: primaryTeal, width: 1.5),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: Color(0xFFF44336)),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: const BorderSide(color: Color(0xFFF44336), width: 1.5),
        ),
      ),
      dropdownMenuTheme: DropdownMenuThemeData(
        textStyle: bodyTextTheme.bodyMedium,
        inputDecorationTheme: InputDecorationTheme(
          filled: true,
          fillColor: surface,
          contentPadding:
              const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: secondaryTeal,
          side: const BorderSide(color: secondaryTeal),
          shape:
              RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
        ),
      ),
    );
  }

  Widget _resolveHome(AppState state) {
    if (!state.isInitialized) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }
    return const HomeScreen();
  }
}

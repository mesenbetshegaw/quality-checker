import 'package:material_ui/material_ui.dart';

ThemeData buildAppTheme() {
  final scheme = ColorScheme.fromSeed(seedColor: const Color(0xff087f5b));
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    scaffoldBackgroundColor: const Color(0xfff7faf8),
    appBarTheme: AppBarTheme(
        backgroundColor: scheme.primary, foregroundColor: Colors.white),
    cardTheme: const CardThemeData(margin: EdgeInsets.zero),
  );
}

import 'package:material_ui/material_ui.dart';

import 'core/theme.dart';
import 'screens/home_screen.dart';

class EthioGuardApp extends StatelessWidget {
  const EthioGuardApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'EthioGuard',
      debugShowCheckedModeBanner: false,
      theme: buildAppTheme(),
      home: const HomeScreen(),
    );
  }
}

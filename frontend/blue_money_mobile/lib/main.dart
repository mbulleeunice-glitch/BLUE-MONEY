import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/constants/app_constants.dart';
import 'package:blue_money_mobile/screens/auth/login_screen.dart';

void main() {
  runApp(const BlueMoneyApp());
}

class BlueMoneyApp extends StatelessWidget {
  const BlueMoneyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: AppConstants.appName,
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
        useMaterial3: true,
      ),
      home: const LoginScreen(),
    );
  }
}

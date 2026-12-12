import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/models/xaf_amount.dart';

class MoneyText extends StatelessWidget {
  const MoneyText({required this.amount, super.key, this.style});

  final XafAmount amount;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    return Text(amount.display, style: style);
  }
}

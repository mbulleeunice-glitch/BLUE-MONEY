import 'package:material_ui/material_ui.dart';
import 'package:monipay_mobile/models/xaf_amount.dart';

class MoneyText extends StatelessWidget {
  const MoneyText({required this.amountXaf, super.key, this.style});

  final int amountXaf;
  final TextStyle? style;

  @override
  Widget build(BuildContext context) {
    return Text(formatXafAmount(amountXaf), style: style);
  }
}

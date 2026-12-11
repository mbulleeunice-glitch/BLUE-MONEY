import 'package:monipay_mobile/models/xaf_amount.dart';

class WalletBalance {
  const WalletBalance({required this.balanceXaf});

  final int balanceXaf;

  factory WalletBalance.fromJson(Map<String, dynamic> json) {
    return WalletBalance(balanceXaf: parseXafAmount(json['balanceXaf']));
  }
}

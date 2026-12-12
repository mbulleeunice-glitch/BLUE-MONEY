import 'package:blue_money_mobile/models/xaf_amount.dart';

/// Portefeuille XAF renvoyé par `GET /wallet`.
class WalletAccount {
  const WalletAccount({
    required this.id,
    required this.walletNumber,
    required this.currency,
    required this.status,
    required this.balance,
  });

  final String id;
  final String walletNumber;
  final String currency;
  final String status;
  final XafAmount balance;

  bool get isActive => status == 'ACTIVE';

  factory WalletAccount.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final walletNumber = json['wallet_number'];
    final currency = json['currency'];
    final status = json['status'];
    if (id is! String ||
        walletNumber is! String ||
        currency is! String ||
        status is! String) {
      throw const FormatException('Portefeuille invalide reçu du serveur.');
    }

    return WalletAccount(
      id: id,
      walletNumber: walletNumber,
      currency: currency,
      status: status,
      balance: XafAmount.parse(json['balance']),
    );
  }

  factory WalletAccount.fromWalletResponse(Map<String, dynamic> json) {
    final wallet = json['wallet'];
    if (wallet is! Map<String, dynamic>) {
      throw const FormatException('Réponse portefeuille invalide.');
    }
    return WalletAccount.fromJson(wallet);
  }
}

import 'package:monipay_mobile/models/xaf_amount.dart';

class MoneyTransaction {
  const MoneyTransaction({
    required this.id,
    required this.type,
    required this.amountXaf,
    required this.status,
    required this.createdAt,
  });

  final String id;
  final String type;
  final int amountXaf;
  final String status;
  final String createdAt;

  factory MoneyTransaction.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final type = json['type'];
    final status = json['status'];
    final createdAt = json['createdAt'];

    if (id is! String ||
        type is! String ||
        status is! String ||
        createdAt is! String) {
      throw const FormatException(
        'Transaction reçue avec des champs invalides.',
      );
    }

    return MoneyTransaction(
      id: id,
      type: type,
      amountXaf: parseXafAmount(json['amountXaf']),
      status: status,
      createdAt: createdAt,
    );
  }
}

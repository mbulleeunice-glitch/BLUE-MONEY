import 'package:blue_money_mobile/models/xaf_amount.dart';

enum TransactionDirection { debit, credit, none }

/// Écriture visible dans l'historique du portefeuille.
class MoneyTransaction {
  const MoneyTransaction({
    required this.id,
    required this.reference,
    required this.type,
    required this.status,
    required this.currency,
    required this.amount,
    required this.feeAmount,
    required this.direction,
    required this.counterparty,
    required this.description,
    required this.createdAt,
    required this.completedAt,
  });

  final String id;
  final String reference;
  final String type;
  final String status;
  final String currency;
  final XafAmount amount;
  final XafAmount feeAmount;
  final TransactionDirection direction;
  final String? counterparty;
  final String? description;
  final String? createdAt;
  final String? completedAt;

  bool get isDebit => direction == TransactionDirection.debit;

  bool get isCredit => direction == TransactionDirection.credit;

  factory MoneyTransaction.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final reference = json['reference'];
    final type = json['type'];
    final status = json['status'];
    final currency = json['currency'];
    if (id is! String ||
        reference is! String ||
        type is! String ||
        status is! String ||
        currency is! String) {
      throw const FormatException('Transaction invalide reçue du serveur.');
    }

    final amount = XafAmount.tryParse(json['amount']);
    if (amount == null) {
      throw const FormatException('Montant de transaction invalide.');
    }

    return MoneyTransaction(
      id: id,
      reference: reference,
      type: type,
      status: status,
      currency: currency,
      amount: amount,
      feeAmount: XafAmount.tryParse(json['fee_amount']) ?? const XafAmount(0),
      direction: _parseDirection(json['direction']),
      counterparty: _optionalString(json['counterparty']),
      description: _optionalString(json['description']),
      createdAt: _optionalString(json['created_at']),
      completedAt: _optionalString(json['completed_at']),
    );
  }

  factory MoneyTransaction.fromEnvelope(Map<String, dynamic> json) {
    final transaction = json['transaction'];
    if (transaction is! Map<String, dynamic>) {
      throw const FormatException('Réponse de transaction invalide.');
    }
    return MoneyTransaction.fromJson(transaction);
  }

  static TransactionDirection _parseDirection(Object? raw) {
    return switch (raw) {
      'DEBIT' => TransactionDirection.debit,
      'CREDIT' => TransactionDirection.credit,
      _ => TransactionDirection.none,
    };
  }

  static String? _optionalString(Object? raw) {
    return raw is String && raw.isNotEmpty ? raw : null;
  }
}

class TransactionPage {
  const TransactionPage({
    required this.items,
    required this.page,
    required this.perPage,
    required this.total,
    required this.pages,
  });

  final List<MoneyTransaction> items;
  final int page;
  final int perPage;
  final int total;
  final int pages;

  bool get hasNextPage => page < pages;

  factory TransactionPage.fromJson(Map<String, dynamic> json) {
    final rawItems = json['items'];
    if (rawItems is! List) {
      throw const FormatException('Liste de transactions invalide.');
    }

    final items = rawItems
        .map((item) {
          if (item is! Map<String, dynamic>) {
            throw const FormatException(
              'Transaction invalide reçue du serveur.',
            );
          }
          return MoneyTransaction.fromJson(item);
        })
        .toList(growable: false);

    return TransactionPage(
      items: items,
      page: _asInt(json['page'], 1),
      perPage: _asInt(json['per_page'], items.length),
      total: _asInt(json['total'], items.length),
      pages: _asInt(json['pages'], 1),
    );
  }

  static int _asInt(Object? value, int fallback) {
    return value is int ? value : fallback;
  }
}

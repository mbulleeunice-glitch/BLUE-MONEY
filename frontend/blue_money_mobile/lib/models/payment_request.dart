import 'package:blue_money_mobile/models/request_kind.dart';
import 'package:blue_money_mobile/models/xaf_amount.dart';

/// Demande de dépôt ou de retrait en attente d'un agent.
class PaymentRequest {
  const PaymentRequest({
    required this.reference,
    required this.type,
    required this.amount,
    required this.currency,
    required this.status,
    required this.walletNumber,
    required this.customerPhone,
    required this.customerName,
    required this.requestedAt,
    required this.approvedAt,
    required this.transactionReference,
  });

  final String reference;
  final String type;
  final XafAmount amount;
  final String? currency;
  final String status;
  final String? walletNumber;
  final String? customerPhone;
  final String? customerName;
  final String? requestedAt;
  final String? approvedAt;
  final String? transactionReference;

  bool get canApprove => status == 'SUBMITTED' || status == 'APPROVED';

  bool get isCompleted => status == 'COMPLETED';

  RequestKind get kind => RequestKind.fromType(type);

  factory PaymentRequest.fromJson(Map<String, dynamic> json) {
    final reference = json['reference'];
    final type = json['type'];
    final status = json['status'];
    if (reference is! String || type is! String || status is! String) {
      throw const FormatException('Demande invalide reçue du serveur.');
    }

    final amount = XafAmount.tryParse(json['amount']);
    if (amount == null) {
      throw const FormatException('Montant de demande invalide.');
    }

    return PaymentRequest(
      reference: reference,
      type: type,
      amount: amount,
      currency: _optionalString(json['currency']),
      status: status,
      walletNumber: _optionalString(json['wallet_number']),
      customerPhone: _optionalString(json['customer_phone']),
      customerName: _optionalString(json['customer_name']),
      requestedAt: _optionalString(json['requested_at']),
      approvedAt: _optionalString(json['approved_at']),
      transactionReference: _optionalString(json['transaction_reference']),
    );
  }

  static PaymentRequest fromEnvelope(
    Map<String, dynamic> json,
    RequestKind kind,
  ) {
    final request = json[kind.responseKey];
    if (request is! Map<String, dynamic>) {
      throw const FormatException('Réponse de demande invalide.');
    }
    return PaymentRequest.fromJson(request);
  }

  static String? _optionalString(Object? raw) {
    return raw is String && raw.isNotEmpty ? raw : null;
  }
}

class PaymentRequestPage {
  const PaymentRequestPage({
    required this.items,
    required this.page,
    required this.perPage,
    required this.total,
    required this.pages,
    required this.scope,
  });

  final List<PaymentRequest> items;
  final int page;
  final int perPage;
  final int total;
  final int pages;
  final String scope;

  bool get isGlobalScope => scope == 'all';

  factory PaymentRequestPage.fromJson(Map<String, dynamic> json) {
    final rawItems = json['items'];
    if (rawItems is! List) {
      throw const FormatException('Liste de demandes invalide.');
    }

    final items = rawItems
        .map((item) {
          if (item is! Map<String, dynamic>) {
            throw const FormatException('Demande invalide reçue du serveur.');
          }
          return PaymentRequest.fromJson(item);
        })
        .toList(growable: false);

    final scope = json['scope'];

    return PaymentRequestPage(
      items: items,
      page: _asInt(json['page'], 1),
      perPage: _asInt(json['per_page'], items.length),
      total: _asInt(json['total'], items.length),
      pages: _asInt(json['pages'], 1),
      scope: scope is String ? scope : 'own',
    );
  }

  static int _asInt(Object? value, int fallback) {
    return value is int ? value : fallback;
  }
}

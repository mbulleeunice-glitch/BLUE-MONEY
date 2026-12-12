import 'package:blue_money_mobile/models/payment_request.dart';
import 'package:blue_money_mobile/models/request_kind.dart';
import 'package:blue_money_mobile/models/transaction.dart';
import 'package:blue_money_mobile/models/wallet_account.dart';
import 'package:blue_money_mobile/models/xaf_amount.dart';
import 'package:blue_money_mobile/services/api_service.dart';
import 'package:blue_money_mobile/services/app_session.dart';

/// Toutes les opérations du portefeuille passent par le backend.
///
/// Le client n'ajuste jamais un solde localement : après une opération, il
/// recharge `GET /wallet` pour obtenir la valeur recalculée par le serveur.
class WalletService {
  WalletService({ApiService? apiService})
    : _api = apiService ?? ApiService(token: AppSession.instance.token);

  final ApiService _api;

  Future<WalletAccount> fetchWallet() async {
    final response = await _api.get('/wallet');
    return WalletAccount.fromWalletResponse(response);
  }

  Future<TransactionPage> fetchTransactions({
    int page = 1,
    int perPage = 20,
    String? type,
    String? status,
  }) async {
    final response = await _api.get(
      '/wallet/transactions',
      query: {
        'page': '$page',
        'per_page': '$perPage',
        if (type != null && type.isNotEmpty) 'type': type,
        if (status != null && status.isNotEmpty) 'status': status,
      },
    );
    return TransactionPage.fromJson(response);
  }

  Future<MoneyTransaction> transfer({
    required String receiverPhone,
    required XafAmount amount,
    required String idempotencyKey,
    String? description,
  }) async {
    final trimmedDescription = description?.trim();
    final response = await _api.post(
      '/wallet/transfer',
      body: {
        'receiver_phone': receiverPhone.trim(),
        'amount': amount.apiValue,
        'idempotency_key': idempotencyKey,
        if (trimmedDescription != null && trimmedDescription.isNotEmpty)
          'description': trimmedDescription,
      },
    );
    return MoneyTransaction.fromEnvelope(response);
  }

  Future<PaymentRequest> createRequest(
    RequestKind kind, {
    required XafAmount amount,
    String? idempotencyKey,
  }) async {
    final response = await _api.post(
      '/wallet/${kind.pathSegment}',
      body: {
        'amount': amount.apiValue,
        if (idempotencyKey != null && idempotencyKey.isNotEmpty)
          'idempotency_key': idempotencyKey,
      },
    );
    return PaymentRequest.fromEnvelope(response, kind);
  }

  Future<PaymentRequestPage> fetchRequests(
    RequestKind kind, {
    String? status,
    int page = 1,
    int perPage = 20,
  }) async {
    final response = await _api.get(
      '/wallet/${kind.pathSegment}',
      query: {
        'page': '$page',
        'per_page': '$perPage',
        if (status != null && status.isNotEmpty) 'status': status,
      },
    );
    return PaymentRequestPage.fromJson(response);
  }

  Future<MoneyTransaction> approveRequest(
    RequestKind kind,
    String reference, {
    required String idempotencyKey,
  }) async {
    final response = await _api.post(
      '/wallet/${kind.pathSegment}/${Uri.encodeComponent(reference)}/approve',
      body: {'idempotency_key': idempotencyKey},
    );
    return MoneyTransaction.fromEnvelope(response);
  }
}

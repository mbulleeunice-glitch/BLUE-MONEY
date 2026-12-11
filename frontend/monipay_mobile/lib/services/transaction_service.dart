import 'package:monipay_mobile/models/transaction.dart';
import 'package:monipay_mobile/models/wallet_balance.dart';
import 'package:monipay_mobile/services/api_service.dart';

class TransactionService {
  TransactionService({ApiService? apiService})
    : _apiService = apiService ?? const ApiService();

  final ApiService _apiService;

  Future<WalletBalance> fetchBalance() async {
    final response = await _apiService.get(
      'wallet/balance',
      mockResponse: const {'balanceXaf': 125000},
    );
    return WalletBalance.fromJson(response);
  }

  Future<List<MoneyTransaction>> fetchTransactions({
    bool history = false,
  }) async {
    final response = await _apiService.get(
      history ? 'transactions/history' : 'transactions',
      mockResponse: {
        'transactions': [
          {
            'id': 'demo-1',
            'type': 'Dépôt',
            'amountXaf': 25000,
            'status': 'Terminé',
            'createdAt': '2026-12-10T09:00:00Z',
          },
          {
            'id': 'demo-2',
            'type': 'Transfert',
            'amountXaf': 5000,
            'status': 'Terminé',
            'createdAt': '2026-12-09T15:30:00Z',
          },
        ],
      },
    );
    final items = response['transactions'];
    if (items is! List) {
      throw const FormatException('La liste des transactions est invalide.');
    }

    return items
        .map((item) {
          if (item is! Map<String, dynamic>) {
            throw const FormatException(
              'Transaction reçue avec un format invalide.',
            );
          }
          return MoneyTransaction.fromJson(item);
        })
        .toList(growable: false);
  }
}

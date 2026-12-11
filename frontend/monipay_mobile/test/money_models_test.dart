import 'package:flutter_test/flutter_test.dart';
import 'package:monipay_mobile/models/wallet_balance.dart';
import 'package:monipay_mobile/models/xaf_amount.dart';
import 'package:monipay_mobile/services/transaction_service.dart';

void main() {
  group('Montants XAF', () {
    test('accepte les entiers sans décimales', () {
      expect(parseXafAmount(125000), 125000);
      expect(parseXafAmount('125000'), 125000);
      expect(formatXafAmount(125000), '125000 FCFA');
    });

    test('refuse les nombres à virgule flottante', () {
      expect(() => parseXafAmount(12.5), throwsFormatException);
    });
  });

  test('le solde mocké est repris tel quel, sans calcul', () async {
    final balance = await TransactionService().fetchBalance();

    expect(balance, isA<WalletBalance>());
    expect(balance.balanceXaf, 125000);
  });
}

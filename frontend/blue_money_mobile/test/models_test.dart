import 'package:flutter_test/flutter_test.dart';
import 'package:blue_money_mobile/models/auth_session.dart';
import 'package:blue_money_mobile/models/payment_request.dart';
import 'package:blue_money_mobile/models/request_kind.dart';
import 'package:blue_money_mobile/models/transaction.dart';
import 'package:blue_money_mobile/models/wallet_account.dart';
import 'package:blue_money_mobile/models/xaf_amount.dart';

void main() {
  group('XafAmount', () {
    test('lit les chaînes et les entiers du backend', () {
      expect(XafAmount.parse('25000').value, 25000);
      expect(XafAmount.parse(25000).value, 25000);
      expect(XafAmount.parse('25000').apiValue, '25000');
    });

    test('refuse les décimales et les valeurs négatives', () {
      expect(XafAmount.tryParse('12.5'), isNull);
      expect(XafAmount.tryParse(12.5), isNull);
      expect(XafAmount.tryParse('-1'), isNull);
      expect(() => XafAmount.parse('abc'), throwsFormatException);
    });

    test('accepte une saisie utilisateur avec espaces', () {
      expect(XafAmount.tryParseUserInput('1 250 000')?.value, 1250000);
      expect(XafAmount.tryParseUserInput('5000')?.value, 5000);
    });

    test('formate les milliers', () {
      expect(const XafAmount(125000).display, '125 000 FCFA');
      expect(const XafAmount(0).display, '0 FCFA');
      expect(const XafAmount(999).display, '999 FCFA');
    });
  });

  group('AuthSession', () {
    test('lit le token, l’utilisateur et les rôles', () {
      final session = AuthSession.fromJson({
        'token': 'jeton',
        'user': {'full_name': 'Client Demo', 'phone': '+237650000001'},
        'roles': ['CUSTOMER'],
        'token_type': 'Bearer',
      });

      expect(session.token, 'jeton');
      expect(session.user.fullName, 'Client Demo');
      expect(session.isAgent, isFalse);
    });

    test('détecte un agent ou un administrateur', () {
      AuthSession sessionFor(List<String> roles) => AuthSession.fromJson({
        'token': 'jeton',
        'user': {'full_name': 'Agent', 'phone': '+237650000099'},
        'roles': roles,
      });

      expect(sessionFor(['AGENT']).isAgent, isTrue);
      expect(sessionFor(['ADMIN']).isAgent, isTrue);
      expect(sessionFor(['CUSTOMER']).isAgent, isFalse);
    });

    test('accepte un token de secours pour /auth/me', () {
      final session = AuthSession.fromJson({
        'user': {'full_name': 'Client Demo', 'phone': '+237650000001'},
        'roles': ['CUSTOMER'],
      }, fallbackToken: 'jeton-memorise');

      expect(session.token, 'jeton-memorise');
    });

    test('refuse une réponse sans token', () {
      expect(
        () => AuthSession.fromJson({
          'user': {'full_name': 'Client Demo', 'phone': '+237650000001'},
          'roles': ['CUSTOMER'],
        }),
        throwsFormatException,
      );
    });
  });

  group('WalletAccount', () {
    test('lit le portefeuille et son solde en chaîne', () {
      final wallet = WalletAccount.fromWalletResponse({
        'wallet': {
          'id': 'e1d2',
          'wallet_number': 'BM-WAL-1FCEE54F3673',
          'currency': 'XAF',
          'status': 'ACTIVE',
          'balance': '25000',
        },
      });

      expect(wallet.walletNumber, 'BM-WAL-1FCEE54F3673');
      expect(wallet.balance.value, 25000);
      expect(wallet.isActive, isTrue);
    });
  });

  group('MoneyTransaction', () {
    test('lit le sens et la contrepartie', () {
      final transaction = MoneyTransaction.fromJson({
        'id': '7f0c',
        'reference': 'BM-TRX-2026-1A2B3C4D',
        'type': 'TRANSFER',
        'status': 'COMPLETED',
        'currency': 'XAF',
        'amount': '2500',
        'fee_amount': '0',
        'direction': 'DEBIT',
        'counterparty': '+237650000002',
        'description': 'Remboursement',
        'created_at': '2026-12-12T09:30:00+00:00',
        'completed_at': '2026-12-12T09:30:00+00:00',
      });

      expect(transaction.isDebit, isTrue);
      expect(transaction.counterparty, '+237650000002');
      expect(transaction.amount.value, 2500);
      expect(transaction.feeAmount.value, 0);
    });

    test('lit une page paginée', () {
      final page = TransactionPage.fromJson({
        'items': [
          {
            'id': 'a',
            'reference': 'BM-TRX-1',
            'type': 'DEPOSIT',
            'status': 'COMPLETED',
            'currency': 'XAF',
            'amount': '5000',
            'fee_amount': '0',
            'direction': null,
            'counterparty': null,
            'description': null,
            'created_at': '2026-12-12T09:30:00+00:00',
            'completed_at': null,
          },
        ],
        'page': 1,
        'per_page': 20,
        'total': 1,
        'pages': 1,
      });

      expect(page.items, hasLength(1));
      expect(page.hasNextPage, isFalse);
      expect(page.items.single.direction, TransactionDirection.none);
      expect(page.items.single.isCredit, isFalse);
    });
  });

  group('PaymentRequest', () {
    test('lit une demande de dépôt approuvable', () {
      final request = PaymentRequest.fromJson({
        'reference': 'BM-DEP-2026-748CB2E2',
        'type': 'DEPOSIT',
        'amount': '5000',
        'currency': 'XAF',
        'status': 'SUBMITTED',
        'wallet_number': 'BM-WAL-1FCEE54F3673',
        'customer_phone': '+237650000001',
        'customer_name': 'Client Demo',
        'requested_at': '2026-12-12T09:30:00+00:00',
        'approved_at': null,
        'transaction_reference': null,
      });

      expect(request.kind, RequestKind.deposit);
      expect(request.canApprove, isTrue);
      expect(request.amount.display, '5 000 FCFA');
    });

    test('lit une page de demandes et son scope', () {
      final page = PaymentRequestPage.fromJson({
        'items': const [],
        'page': 1,
        'per_page': 50,
        'total': 0,
        'pages': 0,
        'scope': 'all',
      });

      expect(page.items, isEmpty);
      expect(page.isGlobalScope, isTrue);
    });
  });

  group('RequestKind', () {
    test('donne les segments et clés du backend', () {
      expect(RequestKind.deposit.pathSegment, 'deposits');
      expect(RequestKind.deposit.responseKey, 'deposit');
      expect(RequestKind.withdrawal.pathSegment, 'withdrawals');
      expect(RequestKind.withdrawal.transactionType, 'WITHDRAWAL');
      expect(RequestKind.fromType('WITHDRAWAL'), RequestKind.withdrawal);
      expect(RequestKind.fromType('DEPOSIT'), RequestKind.deposit);
    });
  });
}

import 'package:material_ui/material_ui.dart';
import 'package:monipay_mobile/models/wallet_balance.dart';
import 'package:monipay_mobile/screens/history/history_screen.dart';
import 'package:monipay_mobile/screens/transactions/transactions_screen.dart';
import 'package:monipay_mobile/screens/wallet/wallet_screen.dart';
import 'package:monipay_mobile/services/transaction_service.dart';
import 'package:monipay_mobile/widgets/money_text.dart';

class DashboardScreen extends StatelessWidget {
  DashboardScreen({required this.userName, super.key});

  final String userName;
  final Future<WalletBalance> _balance = TransactionService().fetchBalance();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Accueil')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text('Bonjour, $userName'),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: FutureBuilder<WalletBalance>(
                future: _balance,
                builder: (context, snapshot) {
                  if (snapshot.hasError) {
                    return Text('Erreur : ${snapshot.error}');
                  }
                  if (!snapshot.hasData) {
                    return const CircularProgressIndicator();
                  }
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('Solde du portefeuille'),
                      const SizedBox(height: 8),
                      MoneyText(
                        amountXaf: snapshot.data!.balanceXaf,
                        style: Theme.of(context).textTheme.headlineSmall,
                      ),
                    ],
                  );
                },
              ),
            ),
          ),
          ListTile(
            title: const Text('Mon portefeuille'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(builder: (_) => const WalletScreen()),
            ),
          ),
          ListTile(
            title: const Text('Transactions récentes'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) => const TransactionsScreen(),
              ),
            ),
          ),
          ListTile(
            title: const Text('Historique'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.of(context).push(
              MaterialPageRoute<void>(builder: (_) => const HistoryScreen()),
            ),
          ),
        ],
      ),
    );
  }
}

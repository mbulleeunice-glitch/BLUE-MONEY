import 'package:material_ui/material_ui.dart';
import 'package:monipay_mobile/models/wallet_balance.dart';
import 'package:monipay_mobile/services/transaction_service.dart';
import 'package:monipay_mobile/widgets/money_text.dart';

class WalletScreen extends StatelessWidget {
  const WalletScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Portefeuille')),
      body: Center(
        child: FutureBuilder<WalletBalance>(
          future: TransactionService().fetchBalance(),
          builder: (context, snapshot) {
            if (snapshot.hasError) {
              return Text('Erreur : ${snapshot.error}');
            }
            if (!snapshot.hasData) {
              return const CircularProgressIndicator();
            }
            return Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Text('Solde fourni par le serveur'),
                const SizedBox(height: 8),
                MoneyText(
                  amountXaf: snapshot.data!.balanceXaf,
                  style: Theme.of(context).textTheme.headlineMedium,
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

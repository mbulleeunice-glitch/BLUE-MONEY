import 'package:material_ui/material_ui.dart';
import 'package:monipay_mobile/models/transaction.dart';
import 'package:monipay_mobile/widgets/money_text.dart';

class TransactionList extends StatelessWidget {
  const TransactionList({required this.transactions, super.key});

  final Future<List<MoneyTransaction>> transactions;

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<List<MoneyTransaction>>(
      future: transactions,
      builder: (context, snapshot) {
        if (snapshot.hasError) {
          return Center(child: Text('Erreur : ${snapshot.error}'));
        }
        if (!snapshot.hasData) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snapshot.data!.isEmpty) {
          return const Center(child: Text('Aucune transaction.'));
        }

        return ListView.builder(
          itemCount: snapshot.data!.length,
          itemBuilder: (context, index) {
            final transaction = snapshot.data![index];
            return ListTile(
              title: Text(transaction.type),
              subtitle: Text(
                '${transaction.status} · ${transaction.createdAt}',
              ),
              trailing: MoneyText(amountXaf: transaction.amountXaf),
            );
          },
        );
      },
    );
  }
}

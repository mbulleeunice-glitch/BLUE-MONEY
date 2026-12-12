import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/models/transaction.dart';
import 'package:blue_money_mobile/widgets/transaction_tile.dart';

class TransactionList extends StatelessWidget {
  const TransactionList({
    required this.transactions,
    super.key,
    this.shrinkWrap = false,
    this.emptyMessage = 'Aucune opération pour le moment.',
  });

  final List<MoneyTransaction> transactions;
  final bool shrinkWrap;
  final String emptyMessage;

  @override
  Widget build(BuildContext context) {
    if (transactions.isEmpty) {
      return Padding(
        padding: const EdgeInsets.all(24),
        child: Center(child: Text(emptyMessage, textAlign: TextAlign.center)),
      );
    }

    return ListView.separated(
      shrinkWrap: shrinkWrap,
      physics: shrinkWrap ? const NeverScrollableScrollPhysics() : null,
      itemCount: transactions.length,
      separatorBuilder: (context, index) =>
          const Divider(height: 1, indent: 64),
      itemBuilder: (context, index) =>
          TransactionTile(transaction: transactions[index]),
    );
  }
}

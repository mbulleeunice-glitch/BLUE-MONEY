import 'package:material_ui/material_ui.dart';
import 'package:monipay_mobile/services/transaction_service.dart';
import 'package:monipay_mobile/widgets/transaction_list.dart';

class TransactionsScreen extends StatelessWidget {
  const TransactionsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Transactions')),
      body: TransactionList(
        transactions: TransactionService().fetchTransactions(),
      ),
    );
  }
}

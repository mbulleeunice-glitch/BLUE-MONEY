import 'package:material_ui/material_ui.dart';
import 'package:monipay_mobile/services/transaction_service.dart';
import 'package:monipay_mobile/widgets/transaction_list.dart';

class HistoryScreen extends StatelessWidget {
  const HistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Historique')),
      body: TransactionList(
        transactions: TransactionService().fetchTransactions(history: true),
      ),
    );
  }
}

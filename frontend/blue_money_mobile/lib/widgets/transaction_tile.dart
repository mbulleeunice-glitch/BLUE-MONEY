import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/formatters.dart';
import 'package:blue_money_mobile/models/transaction.dart';
import 'package:blue_money_mobile/widgets/status_chip.dart';

class TransactionTile extends StatelessWidget {
  const TransactionTile({required this.transaction, super.key});

  final MoneyTransaction transaction;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final isCredit = transaction.isCredit;
    final isDebit = transaction.isDebit;
    final amountColor = isCredit
        ? scheme.primary
        : (isDebit ? scheme.error : scheme.onSurfaceVariant);
    final sign = isCredit ? '+' : (isDebit ? '−' : '');

    final details = <String>[
      if (transaction.counterparty != null) transaction.counterparty!,
      if (transaction.description != null) transaction.description!,
      formatDateTime(transaction.createdAt),
    ];

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          CircleAvatar(
            radius: 20,
            backgroundColor: scheme.secondaryContainer,
            child: Icon(
              _iconFor(transaction),
              color: scheme.onSecondaryContainer,
              size: 20,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  transactionTypeLabel(transaction.type),
                  style: theme.textTheme.titleSmall,
                ),
                const SizedBox(height: 2),
                Text(details.join(' · '), style: theme.textTheme.bodySmall),
                const SizedBox(height: 6),
                StatusChip(status: transaction.status),
              ],
            ),
          ),
          const SizedBox(width: 8),
          Text(
            '$sign${transaction.amount.display}',
            textAlign: TextAlign.end,
            style: theme.textTheme.titleSmall?.copyWith(color: amountColor),
          ),
        ],
      ),
    );
  }

  IconData _iconFor(MoneyTransaction transaction) {
    return switch (transaction.type) {
      'TRANSFER' => Icons.swap_horiz,
      'DEPOSIT' => Icons.arrow_downward,
      'WITHDRAWAL' => Icons.arrow_upward,
      _ => Icons.receipt_long,
    };
  }
}

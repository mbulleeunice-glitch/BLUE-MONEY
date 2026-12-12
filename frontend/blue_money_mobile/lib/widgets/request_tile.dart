import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/formatters.dart';
import 'package:blue_money_mobile/models/payment_request.dart';
import 'package:blue_money_mobile/widgets/status_chip.dart';

class RequestTile extends StatelessWidget {
  const RequestTile({
    required this.request,
    super.key,
    this.trailing,
    this.showCustomer = true,
  });

  final PaymentRequest request;
  final Widget? trailing;
  final bool showCustomer;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;

    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    request.reference,
                    style: theme.textTheme.titleSmall,
                  ),
                ),
                StatusChip(status: request.status),
              ],
            ),
            const SizedBox(height: 8),
            Text(request.amount.display, style: theme.textTheme.headlineSmall),
            if (showCustomer &&
                (request.customerName != null ||
                    request.customerPhone != null)) ...[
              const SizedBox(height: 6),
              Text(
                [
                  if (request.customerName != null) request.customerName!,
                  if (request.customerPhone != null) request.customerPhone!,
                ].join(' · '),
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: scheme.onSurfaceVariant,
                ),
              ),
            ],
            const SizedBox(height: 6),
            Text(
              '${request.kind.label} · demandée le '
              '${formatDateTime(request.requestedAt)}',
              style: theme.textTheme.bodySmall,
            ),
            if (request.approvedAt != null) ...[
              const SizedBox(height: 2),
              Text(
                'Approuvée le ${formatDateTime(request.approvedAt)}',
                style: theme.textTheme.bodySmall,
              ),
            ],
            if (request.transactionReference != null) ...[
              const SizedBox(height: 2),
              Text(
                'Transaction : ${request.transactionReference}',
                style: theme.textTheme.bodySmall,
              ),
            ],
            if (trailing != null) ...[
              const SizedBox(height: 10),
              Align(alignment: Alignment.centerRight, child: trailing),
            ],
          ],
        ),
      ),
    );
  }
}

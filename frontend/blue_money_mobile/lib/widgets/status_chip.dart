import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/formatters.dart';

class StatusChip extends StatelessWidget {
  const StatusChip({required this.status, super.key});

  final String status;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final (Color background, Color foreground) = switch (status) {
      'COMPLETED' ||
      'APPROVED' => (scheme.primaryContainer, scheme.onPrimaryContainer),
      'SUBMITTED' ||
      'PENDING' ||
      'PROCESSING' => (scheme.tertiaryContainer, scheme.onTertiaryContainer),
      'REJECTED' ||
      'FAILED' ||
      'CANCELLED' ||
      'EXPIRED' => (scheme.errorContainer, scheme.onErrorContainer),
      _ => (scheme.surfaceContainerHighest, scheme.onSurfaceVariant),
    };

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(20),
      ),
      child: Text(
        statusLabel(status),
        style: theme.textTheme.labelSmall?.copyWith(color: foreground),
      ),
    );
  }
}

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/error_text.dart';
import 'package:blue_money_mobile/core/utils/formatters.dart';
import 'package:blue_money_mobile/core/utils/idempotency.dart';
import 'package:blue_money_mobile/models/transaction.dart';
import 'package:blue_money_mobile/models/xaf_amount.dart';
import 'package:blue_money_mobile/services/wallet_service.dart';

class TransferScreen extends StatefulWidget {
  const TransferScreen({super.key});

  @override
  State<TransferScreen> createState() => _TransferScreenState();
}

class _TransferScreenState extends State<TransferScreen> {
  final _receiverController = TextEditingController();
  final _amountController = TextEditingController();
  final _descriptionController = TextEditingController();
  final _walletService = WalletService();

  /// Réutilisée si l'utilisateur réessaie après une coupure réseau.
  String _idempotencyKey = newIdempotencyKey();
  bool _isSubmitting = false;
  String? _errorMessage;
  MoneyTransaction? _lastTransfer;

  @override
  void dispose() {
    _receiverController.dispose();
    _amountController.dispose();
    _descriptionController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final receiver = _receiverController.text.trim();
    final amount = XafAmount.tryParseUserInput(_amountController.text);

    if (receiver.isEmpty) {
      setState(() => _errorMessage = 'Renseigne le numéro du destinataire.');
      return;
    }
    if (amount == null || !amount.isPositive) {
      setState(
        () =>
            _errorMessage = 'Saisis un montant entier positif, sans décimale.',
      );
      return;
    }

    setState(() {
      _isSubmitting = true;
      _errorMessage = null;
    });

    try {
      final transfer = await _walletService.transfer(
        receiverPhone: receiver,
        amount: amount,
        idempotencyKey: _idempotencyKey,
        description: _descriptionController.text,
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _lastTransfer = transfer;
        _idempotencyKey = newIdempotencyKey();
        _amountController.clear();
        _descriptionController.clear();
      });
    } on Object catch (error) {
      setState(() => _errorMessage = describeError(error));
    } finally {
      if (mounted) {
        setState(() => _isSubmitting = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final transfer = _lastTransfer;

    return Scaffold(
      appBar: AppBar(title: const Text('Nouveau transfert')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  TextField(
                    controller: _receiverController,
                    keyboardType: TextInputType.phone,
                    textInputAction: TextInputAction.next,
                    autocorrect: false,
                    decoration: const InputDecoration(
                      labelText: 'Téléphone du destinataire',
                      hintText: '+237650000002',
                      prefixIcon: Icon(Icons.person_outline),
                      border: OutlineInputBorder(),
                    ),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _amountController,
                    keyboardType: TextInputType.number,
                    textInputAction: TextInputAction.next,
                    decoration: const InputDecoration(
                      labelText: 'Montant (FCFA)',
                      hintText: '2500',
                      helperText: 'Minimum 100 FCFA, maximum 1 000 000',
                      prefixIcon: Icon(Icons.payments_outlined),
                      border: OutlineInputBorder(),
                    ),
                  ),
                  const SizedBox(height: 12),
                  TextField(
                    controller: _descriptionController,
                    textInputAction: TextInputAction.done,
                    maxLength: 255,
                    decoration: const InputDecoration(
                      labelText: 'Description (optionnel)',
                      prefixIcon: Icon(Icons.notes_outlined),
                      border: OutlineInputBorder(),
                    ),
                  ),
                  if (_errorMessage != null) ...[
                    const SizedBox(height: 4),
                    Card(
                      color: scheme.errorContainer,
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Icon(
                              Icons.error_outline,
                              color: scheme.onErrorContainer,
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                _errorMessage!,
                                style: TextStyle(
                                  color: scheme.onErrorContainer,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                  const SizedBox(height: 16),
                  FilledButton(
                    onPressed: _isSubmitting ? null : _submit,
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      child: Text(_isSubmitting ? 'Envoi…' : 'Envoyer'),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Le transfert est immédiat et ne demande pas '
                    'd’approbation. Les frais sont indiqués après l’opération.',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: scheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
          ),
          if (transfer != null) ...[
            const SizedBox(height: 16),
            Card(
              color: scheme.primaryContainer,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Icon(
                          Icons.check_circle_outline,
                          color: scheme.onPrimaryContainer,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            'Transfert effectué',
                            style: theme.textTheme.titleMedium?.copyWith(
                              color: scheme.onPrimaryContainer,
                            ),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),
                    Text(
                      transfer.amount.display,
                      style: theme.textTheme.headlineSmall?.copyWith(
                        color: scheme.onPrimaryContainer,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    if (transfer.counterparty != null)
                      Text(
                        'Vers ${transfer.counterparty}',
                        style: TextStyle(color: scheme.onPrimaryContainer),
                      ),
                    const SizedBox(height: 8),
                    Text(
                      'Référence : ${transfer.reference}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: scheme.onPrimaryContainer,
                      ),
                    ),
                    Text(
                      'Frais : ${transfer.feeAmount.display}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: scheme.onPrimaryContainer,
                      ),
                    ),
                    Text(
                      'Statut : ${statusLabel(transfer.status)} · '
                      '${formatDateTime(transfer.completedAt ?? transfer.createdAt)}',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: scheme.onPrimaryContainer,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Align(
                      alignment: Alignment.centerRight,
                      child: FilledButton(
                        onPressed: () => Navigator.of(context).pop(),
                        child: const Text('Retour à l’accueil'),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

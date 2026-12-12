import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/error_text.dart';
import 'package:blue_money_mobile/core/utils/idempotency.dart';
import 'package:blue_money_mobile/models/payment_request.dart';
import 'package:blue_money_mobile/models/request_kind.dart';
import 'package:blue_money_mobile/models/wallet_account.dart';
import 'package:blue_money_mobile/models/xaf_amount.dart';
import 'package:blue_money_mobile/services/wallet_service.dart';
import 'package:blue_money_mobile/widgets/error_retry.dart';
import 'package:blue_money_mobile/widgets/request_tile.dart';

/// Formulaire de dépôt ou de retrait, avec suivi des demandes du client.
///
/// La demande est créée côté serveur puis validée par un agent. Le solde n'est
/// jamais modifié par l'application.
class CashRequestScreen extends StatefulWidget {
  const CashRequestScreen({required this.kind, super.key});

  final RequestKind kind;

  @override
  State<CashRequestScreen> createState() => _CashRequestScreenState();
}

class _CashRequestScreenState extends State<CashRequestScreen> {
  final _amountController = TextEditingController();
  final _walletService = WalletService();

  String _idempotencyKey = newIdempotencyKey();
  bool _isSubmitting = false;
  String? _errorMessage;
  PaymentRequest? _lastRequest;
  late Future<WalletAccount> _walletFuture;
  late Future<PaymentRequestPage> _requestsFuture;

  bool get _isDeposit => widget.kind == RequestKind.deposit;

  @override
  void initState() {
    super.initState();
    _walletFuture = _walletService.fetchWallet();
    _requestsFuture = _walletService.fetchRequests(widget.kind, perPage: 20);
  }

  @override
  void dispose() {
    _amountController.dispose();
    super.dispose();
  }

  Future<void> _refresh() async {
    final wallet = _walletService.fetchWallet();
    final requests = _walletService.fetchRequests(widget.kind, perPage: 20);
    setState(() {
      _walletFuture = wallet;
      _requestsFuture = requests;
    });
    try {
      await Future.wait([wallet, requests]);
    } on Object {
      // L'erreur est déjà rendue par les FutureBuilder.
    }
  }

  Future<void> _submit() async {
    final amount = XafAmount.tryParseUserInput(_amountController.text);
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
      final request = await _walletService.createRequest(
        widget.kind,
        amount: amount,
        idempotencyKey: _idempotencyKey,
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _lastRequest = request;
        _idempotencyKey = newIdempotencyKey();
        _amountController.clear();
        _requestsFuture = _walletService.fetchRequests(
          widget.kind,
          perPage: 20,
        );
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
    final request = _lastRequest;

    return Scaffold(
      appBar: AppBar(title: Text(widget.kind.label)),
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      _isDeposit
                          ? 'Déposer de l’argent chez un agent'
                          : 'Retirer de l’argent chez un agent',
                      style: theme.textTheme.titleMedium,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      _isDeposit
                          ? 'La demande sera créditée après approbation '
                                'par un agent.'
                          : 'Le montant sera débité après approbation '
                                'par un agent.',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: scheme.onSurfaceVariant,
                      ),
                    ),
                    const SizedBox(height: 12),
                    FutureBuilder<WalletAccount>(
                      future: _walletFuture,
                      builder: (context, snapshot) {
                        if (!snapshot.hasData) {
                          return const SizedBox.shrink();
                        }
                        return Text(
                          'Solde disponible : '
                          '${snapshot.data!.balance.display}',
                          style: theme.textTheme.bodyMedium,
                        );
                      },
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: _amountController,
                      keyboardType: TextInputType.number,
                      textInputAction: TextInputAction.done,
                      onSubmitted: (_) => _isSubmitting ? null : _submit(),
                      decoration: const InputDecoration(
                        labelText: 'Montant (FCFA)',
                        hintText: '5000',
                        helperText: 'Minimum 100 FCFA, maximum 1 000 000',
                        prefixIcon: Icon(Icons.payments_outlined),
                        border: OutlineInputBorder(),
                      ),
                    ),
                    if (_errorMessage != null) ...[
                      const SizedBox(height: 12),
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
                        child: Text(
                          _isSubmitting
                              ? 'Envoi…'
                              : 'Demander un ${widget.kind.label.toLowerCase()}',
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            if (request != null) ...[
              const SizedBox(height: 16),
              Card(
                color: scheme.secondaryContainer,
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(
                            Icons.hourglass_top,
                            color: scheme.onSecondaryContainer,
                          ),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              'Demande de ${widget.kind.label.toLowerCase()} envoyée',
                              style: theme.textTheme.titleMedium?.copyWith(
                                color: scheme.onSecondaryContainer,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(
                        request.amount.display,
                        style: theme.textTheme.headlineSmall?.copyWith(
                          color: scheme.onSecondaryContainer,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Référence : ${request.reference}',
                        style: TextStyle(color: scheme.onSecondaryContainer),
                      ),
                      Text(
                        'En attente de validation par un agent.',
                        style: TextStyle(color: scheme.onSecondaryContainer),
                      ),
                    ],
                  ),
                ),
              ),
            ],
            const SizedBox(height: 24),
            Text(
              'Mes demandes de ${widget.kind.pluralLabel.toLowerCase()}',
              style: theme.textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            FutureBuilder<PaymentRequestPage>(
              future: _requestsFuture,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const Padding(
                    padding: EdgeInsets.all(24),
                    child: Center(child: CircularProgressIndicator()),
                  );
                }
                if (snapshot.hasError) {
                  return ErrorRetry(
                    message: describeError(snapshot.error!),
                    onRetry: _refresh,
                  );
                }
                final items = snapshot.data!.items;
                if (items.isEmpty) {
                  return Padding(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    child: Text(
                      'Aucune demande pour le moment.',
                      style: theme.textTheme.bodyMedium,
                    ),
                  );
                }
                return Column(
                  children: [
                    for (final item in items)
                      RequestTile(request: item, showCustomer: false),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

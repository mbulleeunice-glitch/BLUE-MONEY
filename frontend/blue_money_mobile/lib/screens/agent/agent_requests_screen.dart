import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/error_text.dart';
import 'package:blue_money_mobile/core/utils/idempotency.dart';
import 'package:blue_money_mobile/models/payment_request.dart';
import 'package:blue_money_mobile/models/request_kind.dart';
import 'package:blue_money_mobile/services/wallet_service.dart';
import 'package:blue_money_mobile/widgets/error_retry.dart';
import 'package:blue_money_mobile/widgets/request_tile.dart';

class AgentRequestsScreen extends StatelessWidget {
  const AgentRequestsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 2,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Espace agent'),
          bottom: const TabBar(
            tabs: [
              Tab(text: 'Dépôts'),
              Tab(text: 'Retraits'),
            ],
          ),
        ),
        body: const TabBarView(
          children: [
            _RequestQueue(kind: RequestKind.deposit),
            _RequestQueue(kind: RequestKind.withdrawal),
          ],
        ),
      ),
    );
  }
}

class _RequestQueue extends StatefulWidget {
  const _RequestQueue({required this.kind});

  final RequestKind kind;

  @override
  State<_RequestQueue> createState() => _RequestQueueState();
}

class _RequestQueueState extends State<_RequestQueue> {
  late final WalletService _walletService;
  late Future<PaymentRequestPage> _future;
  String? _approvingReference;

  @override
  void initState() {
    super.initState();
    _walletService = WalletService();
    _future = _fetch();
  }

  Future<PaymentRequestPage> _fetch() {
    return _walletService.fetchRequests(
      widget.kind,
      status: 'SUBMITTED',
      perPage: 50,
    );
  }

  Future<void> _refresh() async {
    final future = _fetch();
    setState(() => _future = future);
    try {
      await future;
    } on Object {
      // L'erreur est déjà rendue par le FutureBuilder.
    }
  }

  Future<void> _approve(PaymentRequest request) async {
    final customer =
        request.customerName ?? request.customerPhone ?? 'ce client';
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text('Approuver ce ${widget.kind.label.toLowerCase()} ?'),
        content: Text(
          '${request.amount.display} pour $customer.\n'
          'Référence : ${request.reference}',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Annuler'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Approuver'),
          ),
        ],
      ),
    );

    if (confirmed != true || !mounted) {
      return;
    }

    setState(() => _approvingReference = request.reference);
    try {
      final transaction = await _walletService.approveRequest(
        widget.kind,
        request.reference,
        idempotencyKey: newIdempotencyKey(),
      );
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            '${widget.kind.label} approuvé : ${transaction.reference}',
          ),
        ),
      );
      await _refresh();
    } on Object catch (error) {
      if (!mounted) {
        return;
      }
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(describeError(error))));
    } finally {
      if (mounted) {
        setState(() => _approvingReference = null);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return RefreshIndicator(
      onRefresh: _refresh,
      child: FutureBuilder<PaymentRequestPage>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              children: [
                ErrorRetry(
                  message: describeError(snapshot.error!),
                  onRetry: _refresh,
                ),
              ],
            );
          }

          final items = snapshot.data!.items;
          if (items.isEmpty) {
            return ListView(
              physics: const AlwaysScrollableScrollPhysics(),
              children: [
                Padding(
                  padding: const EdgeInsets.all(32),
                  child: Column(
                    children: [
                      const Icon(Icons.inbox_outlined, size: 40),
                      const SizedBox(height: 8),
                      Text(
                        'Aucune demande de '
                        '${widget.kind.label.toLowerCase()} en attente.',
                        textAlign: TextAlign.center,
                      ),
                    ],
                  ),
                ),
              ],
            );
          }

          return ListView.builder(
            physics: const AlwaysScrollableScrollPhysics(),
            itemCount: items.length,
            itemBuilder: (context, index) {
              final request = items[index];
              final isApproving = _approvingReference == request.reference;
              return RequestTile(
                request: request,
                trailing: FilledButton.icon(
                  onPressed: isApproving ? null : () => _approve(request),
                  icon: isApproving
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.check),
                  label: Text(isApproving ? 'Validation…' : 'Approuver'),
                ),
              );
            },
          );
        },
      ),
    );
  }
}

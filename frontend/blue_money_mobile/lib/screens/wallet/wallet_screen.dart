import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/error_text.dart';
import 'package:blue_money_mobile/models/wallet_account.dart';
import 'package:blue_money_mobile/services/wallet_service.dart';
import 'package:blue_money_mobile/widgets/error_retry.dart';
import 'package:blue_money_mobile/widgets/status_chip.dart';

class WalletScreen extends StatefulWidget {
  const WalletScreen({super.key});

  @override
  State<WalletScreen> createState() => _WalletScreenState();
}

class _WalletScreenState extends State<WalletScreen> {
  final _walletService = WalletService();
  late Future<WalletAccount> _walletFuture;

  @override
  void initState() {
    super.initState();
    _walletFuture = _walletService.fetchWallet();
  }

  Future<void> _refresh() async {
    final future = _walletService.fetchWallet();
    setState(() => _walletFuture = future);
    try {
      await future;
    } on Object {
      // L'erreur est déjà rendue par le FutureBuilder.
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;

    return Scaffold(
      appBar: AppBar(title: const Text('Mon portefeuille')),
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16),
          children: [
            FutureBuilder<WalletAccount>(
              future: _walletFuture,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const SizedBox(
                    height: 180,
                    child: Center(child: CircularProgressIndicator()),
                  );
                }
                if (snapshot.hasError) {
                  return Card(
                    child: ErrorRetry(
                      message: describeError(snapshot.error!),
                      onRetry: _refresh,
                    ),
                  );
                }

                final wallet = snapshot.data!;
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Card(
                      color: scheme.primary,
                      child: Padding(
                        padding: const EdgeInsets.all(20),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Solde disponible',
                              style: theme.textTheme.bodyMedium?.copyWith(
                                color: scheme.onPrimary,
                              ),
                            ),
                            const SizedBox(height: 8),
                            Text(
                              wallet.balance.display,
                              style: theme.textTheme.headlineMedium?.copyWith(
                                color: scheme.onPrimary,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                            const SizedBox(height: 8),
                            Row(
                              children: [
                                Expanded(
                                  child: Text(
                                    wallet.walletNumber,
                                    style: theme.textTheme.bodySmall?.copyWith(
                                      color: scheme.onPrimary,
                                    ),
                                  ),
                                ),
                                StatusChip(status: wallet.status),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                    Card(
                      child: Column(
                        children: [
                          ListTile(
                            leading: const Icon(Icons.tag),
                            title: const Text('Numéro de portefeuille'),
                            subtitle: Text(wallet.walletNumber),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.currency_exchange),
                            title: const Text('Devise'),
                            subtitle: Text(wallet.currency),
                          ),
                          const Divider(height: 1),
                          ListTile(
                            leading: const Icon(Icons.verified_outlined),
                            title: const Text('Statut'),
                            subtitle: Text(wallet.status),
                            trailing: StatusChip(status: wallet.status),
                          ),
                        ],
                      ),
                    ),
                  ],
                );
              },
            ),
            const SizedBox(height: 16),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Icon(Icons.info_outline, color: scheme.primary),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Text(
                        'Le solde est calculé par le serveur à partir du '
                        'grand livre des opérations. Il est rechargé après '
                        'chaque transfert, dépôt ou retrait approuvé.',
                        style: theme.textTheme.bodySmall,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/error_text.dart';
import 'package:blue_money_mobile/models/request_kind.dart';
import 'package:blue_money_mobile/models/transaction.dart';
import 'package:blue_money_mobile/models/wallet_account.dart';
import 'package:blue_money_mobile/screens/agent/agent_requests_screen.dart';
import 'package:blue_money_mobile/screens/auth/login_screen.dart';
import 'package:blue_money_mobile/screens/cash/cash_request_screen.dart';
import 'package:blue_money_mobile/screens/history/history_screen.dart';
import 'package:blue_money_mobile/screens/transfer/transfer_screen.dart';
import 'package:blue_money_mobile/screens/wallet/wallet_screen.dart';
import 'package:blue_money_mobile/services/app_session.dart';
import 'package:blue_money_mobile/services/auth_service.dart';
import 'package:blue_money_mobile/services/wallet_service.dart';
import 'package:blue_money_mobile/widgets/error_retry.dart';
import 'package:blue_money_mobile/widgets/status_chip.dart';
import 'package:blue_money_mobile/widgets/transaction_list.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  late final WalletService _walletService;
  late Future<WalletAccount> _walletFuture;
  late Future<TransactionPage> _transactionsFuture;

  @override
  void initState() {
    super.initState();
    _walletService = WalletService();
    _walletFuture = _walletService.fetchWallet();
    _transactionsFuture = _walletService.fetchTransactions(perPage: 5);
  }

  Future<void> _refresh() async {
    final wallet = _walletService.fetchWallet();
    final transactions = _walletService.fetchTransactions(perPage: 5);
    setState(() {
      _walletFuture = wallet;
      _transactionsFuture = transactions;
    });
    try {
      await Future.wait([wallet, transactions]);
    } on Object {
      // L'erreur est déjà rendue par les FutureBuilder.
    }
  }

  /// Ouvre un écran puis recharge le tableau de bord au retour : le solde
  /// affiché ne doit jamais être ajusté localement.
  Future<void> _open(Widget screen) async {
    await Navigator.of(context)
        .push<void>(MaterialPageRoute<void>(builder: (_) => screen));
    if (mounted) {
      await _refresh();
    }
  }

  Future<void> _logout() async {
    final token = AppSession.instance.token;
    AppSession.instance.clear();
    if (!mounted) {
      return;
    }
    Navigator.of(context).pushAndRemoveUntil(
      MaterialPageRoute<void>(builder: (_) => const LoginScreen()),
      (route) => false,
    );
    if (token != null) {
      try {
        await AuthService().logout(token);
      } on Object {
        // La session locale est déjà fermée.
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final user = AppSession.instance.user;

    return Scaffold(
      appBar: AppBar(
        title: const Text('BLUE MONEY'),
        actions: [
          IconButton(
            onPressed: _logout,
            tooltip: 'Se déconnecter',
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 32),
          children: [
            Text('Bonjour,', style: theme.textTheme.bodyMedium),
            Text(
              user?.fullName ?? 'Client',
              style: theme.textTheme.headlineSmall?.copyWith(
                fontWeight: FontWeight.bold,
              ),
            ),
            if (user != null)
              Text(
                user.phone,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: scheme.onSurfaceVariant,
                ),
              ),
            const SizedBox(height: 16),
            FutureBuilder<WalletAccount>(
              future: _walletFuture,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const SizedBox(
                    height: 150,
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
                return Card(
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
                        const SizedBox(height: 12),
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
                );
              },
            ),
            const SizedBox(height: 16),
            Row(
              children: [
                _QuickAction(
                  icon: Icons.swap_horiz,
                  label: 'Transfert',
                  onTap: () => _open(const TransferScreen()),
                ),
                const SizedBox(width: 8),
                _QuickAction(
                  icon: Icons.arrow_downward,
                  label: 'Dépôt',
                  onTap: () =>
                      _open(const CashRequestScreen(kind: RequestKind.deposit)),
                ),
                const SizedBox(width: 8),
                _QuickAction(
                  icon: Icons.arrow_upward,
                  label: 'Retrait',
                  onTap: () => _open(
                    const CashRequestScreen(kind: RequestKind.withdrawal),
                  ),
                ),
              ],
            ),
            if (AppSession.instance.isAgent) ...[
              const SizedBox(height: 16),
              Card(
                child: ListTile(
                  leading: const Icon(Icons.verified_user_outlined),
                  title: const Text('Espace agent'),
                  subtitle: const Text(
                    'Approuver les dépôts et retraits en attente',
                  ),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => _open(const AgentRequestsScreen()),
                ),
              ),
            ],
            const SizedBox(height: 24),
            Row(
              children: [
                Expanded(
                  child: Text(
                    'Dernières opérations',
                    style: theme.textTheme.titleMedium,
                  ),
                ),
                TextButton(
                  onPressed: () => _open(const HistoryScreen()),
                  child: const Text('Tout voir'),
                ),
              ],
            ),
            FutureBuilder<TransactionPage>(
              future: _transactionsFuture,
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
                return TransactionList(
                  transactions: snapshot.data!.items,
                  shrinkWrap: true,
                  emptyMessage: 'Aucune opération pour le moment.',
                );
              },
            ),
            const SizedBox(height: 8),
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.account_balance_wallet_outlined),
              title: const Text('Mon portefeuille'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => _open(const WalletScreen()),
            ),
          ],
        ),
      ),
    );
  }
}

class _QuickAction extends StatelessWidget {
  const _QuickAction({
    required this.icon,
    required this.label,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Expanded(
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 4),
            child: Column(
              children: [
                Icon(icon, color: theme.colorScheme.primary),
                const SizedBox(height: 6),
                Text(
                  label,
                  textAlign: TextAlign.center,
                  style: theme.textTheme.labelLarge,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

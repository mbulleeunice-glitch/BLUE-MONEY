import 'package:material_ui/material_ui.dart';
import 'package:blue_money_mobile/core/utils/error_text.dart';
import 'package:blue_money_mobile/models/transaction.dart';
import 'package:blue_money_mobile/services/wallet_service.dart';
import 'package:blue_money_mobile/widgets/error_retry.dart';
import 'package:blue_money_mobile/widgets/transaction_tile.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  static const _allOption = 'ALL';

  final _walletService = WalletService();

  String _typeFilter = _allOption;
  String _statusFilter = _allOption;
  List<MoneyTransaction> _items = const [];
  int _page = 1;
  int _pages = 1;
  bool _isLoading = false;
  bool _isInitialLoading = true;
  String? _error;

  String? get _typeQuery => _typeFilter == _allOption ? null : _typeFilter;

  String? get _statusQuery =>
      _statusFilter == _allOption ? null : _statusFilter;

  @override
  void initState() {
    super.initState();
    _loadFirstPage();
  }

  Future<void> _loadFirstPage() async {
    if (_isLoading) {
      return;
    }
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final result = await _walletService.fetchTransactions(
        page: 1,
        perPage: 20,
        type: _typeQuery,
        status: _statusQuery,
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _items = result.items;
        _page = result.page;
        _pages = result.pages;
      });
    } on Object catch (error) {
      if (mounted) {
        setState(() => _error = describeError(error));
      }
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _isInitialLoading = false;
        });
      }
    }
  }

  Future<void> _loadNextPage() async {
    if (_isLoading || _page >= _pages) {
      return;
    }
    setState(() {
      _isLoading = true;
      _error = null;
    });
    try {
      final result = await _walletService.fetchTransactions(
        page: _page + 1,
        perPage: 20,
        type: _typeQuery,
        status: _statusQuery,
      );
      if (!mounted) {
        return;
      }
      setState(() {
        _items = [..._items, ...result.items];
        _page = result.page;
        _pages = result.pages;
      });
    } on Object catch (error) {
      if (mounted) {
        setState(() => _error = describeError(error));
      }
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  void _changeType(String? value) {
    if (_isLoading || value == null || value == _typeFilter) {
      return;
    }
    setState(() {
      _typeFilter = value;
      _isInitialLoading = true;
      _items = const [];
      _page = 1;
      _pages = 1;
    });
    _loadFirstPage();
  }

  void _changeStatus(String? value) {
    if (_isLoading || value == null || value == _statusFilter) {
      return;
    }
    setState(() {
      _statusFilter = value;
      _isInitialLoading = true;
      _items = const [];
      _page = 1;
      _pages = 1;
    });
    _loadFirstPage();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Historique')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: Row(
              children: [
                Expanded(
                  child: DropdownButton<String>(
                    value: _typeFilter,
                    isExpanded: true,
                    onChanged: _isLoading ? null : _changeType,
                    items: const [
                      DropdownMenuItem(
                        value: _allOption,
                        child: Text('Tous les types'),
                      ),
                      DropdownMenuItem(
                        value: 'TRANSFER',
                        child: Text('Transferts'),
                      ),
                      DropdownMenuItem(value: 'DEPOSIT', child: Text('Dépôts')),
                      DropdownMenuItem(
                        value: 'WITHDRAWAL',
                        child: Text('Retraits'),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: DropdownButton<String>(
                    value: _statusFilter,
                    isExpanded: true,
                    onChanged: _isLoading ? null : _changeStatus,
                    items: const [
                      DropdownMenuItem(
                        value: _allOption,
                        child: Text('Tous les statuts'),
                      ),
                      DropdownMenuItem(
                        value: 'COMPLETED',
                        child: Text('Terminé'),
                      ),
                      DropdownMenuItem(
                        value: 'PENDING',
                        child: Text('En attente'),
                      ),
                      DropdownMenuItem(
                        value: 'PROCESSING',
                        child: Text('En cours'),
                      ),
                      DropdownMenuItem(value: 'FAILED', child: Text('Échoué')),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const Divider(height: 1),
          Expanded(child: _buildList()),
        ],
      ),
    );
  }

  Widget _buildList() {
    if (_isInitialLoading) {
      return const Center(child: CircularProgressIndicator());
    }

    if (_items.isEmpty) {
      return RefreshIndicator(
        onRefresh: _loadFirstPage,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: [
            if (_error != null)
              ErrorRetry(message: _error!, onRetry: _loadFirstPage)
            else
              const Padding(
                padding: EdgeInsets.all(32),
                child: Center(child: Text('Aucune opération à afficher.')),
              ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: _loadFirstPage,
      child: ListView.builder(
        physics: const AlwaysScrollableScrollPhysics(),
        itemCount: _items.length + 1,
        itemBuilder: (context, index) {
          if (index < _items.length) {
            return TransactionTile(transaction: _items[index]);
          }
          return _buildFooter();
        },
      ),
    );
  }

  Widget _buildFooter() {
    if (_error != null) {
      return ErrorRetry(message: _error!, onRetry: _loadNextPage);
    }
    if (_page < _pages) {
      return Padding(
        padding: const EdgeInsets.all(16),
        child: Center(
          child: _isLoading
              ? const CircularProgressIndicator()
              : OutlinedButton.icon(
                  onPressed: _loadNextPage,
                  icon: const Icon(Icons.expand_more),
                  label: const Text('Charger plus'),
                ),
        ),
      );
    }
    return const SizedBox(height: 24);
  }
}

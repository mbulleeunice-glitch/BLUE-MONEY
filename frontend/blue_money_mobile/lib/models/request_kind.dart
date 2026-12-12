/// Nature d'une demande nécessitant l'approbation d'un agent.
enum RequestKind {
  deposit(
    pathSegment: 'deposits',
    responseKey: 'deposit',
    label: 'Dépôt',
    pluralLabel: 'Dépôts',
    transactionType: 'DEPOSIT',
  ),
  withdrawal(
    pathSegment: 'withdrawals',
    responseKey: 'withdrawal',
    label: 'Retrait',
    pluralLabel: 'Retraits',
    transactionType: 'WITHDRAWAL',
  );

  const RequestKind({
    required this.pathSegment,
    required this.responseKey,
    required this.label,
    required this.pluralLabel,
    required this.transactionType,
  });

  final String pathSegment;
  final String responseKey;
  final String label;
  final String pluralLabel;
  final String transactionType;

  static RequestKind fromType(String type) {
    return type == 'WITHDRAWAL' ? withdrawal : deposit;
  }
}

String formatDateTime(String? isoDate) {
  if (isoDate == null || isoDate.isEmpty) {
    return '—';
  }
  final date = DateTime.tryParse(isoDate)?.toLocal();
  if (date == null) {
    return isoDate;
  }
  String two(int value) => value.toString().padLeft(2, '0');
  return '${two(date.day)}/${two(date.month)}/${date.year} '
      '${two(date.hour)}:${two(date.minute)}';
}

String transactionTypeLabel(String type) {
  return switch (type) {
    'TRANSFER' => 'Transfert',
    'DEPOSIT' => 'Dépôt',
    'WITHDRAWAL' => 'Retrait',
    'ADJUSTMENT' => 'Ajustement',
    'REFUND' => 'Remboursement',
    _ => type,
  };
}

String statusLabel(String status) {
  return switch (status) {
    'PENDING' => 'En attente',
    'PROCESSING' => 'En cours',
    'COMPLETED' => 'Terminé',
    'FAILED' => 'Échoué',
    'CREATED' => 'Créée',
    'SUBMITTED' => 'En attente',
    'APPROVED' => 'Approuvée',
    'REJECTED' => 'Rejetée',
    'EXPIRED' => 'Expirée',
    'CANCELLED' => 'Annulée',
    'ACTIVE' => 'Actif',
    'INACTIVE' => 'Inactif',
    'SUSPENDED' => 'Suspendu',
    'CLOSED' => 'Fermé',
    _ => status,
  };
}

String directionLabel(String? direction) {
  return switch (direction) {
    'DEBIT' => 'Débit',
    'CREDIT' => 'Crédit',
    _ => '—',
  };
}

int parseXafAmount(Object? value) {
  if (value is int && value >= 0) {
    return value;
  }

  if (value is String) {
    final amount = int.tryParse(value);
    if (amount != null && amount >= 0) {
      return amount;
    }
  }

  throw const FormatException(
    'Un montant XAF doit être un entier positif ou nul.',
  );
}

String formatXafAmount(int amountXaf) => '$amountXaf FCFA';

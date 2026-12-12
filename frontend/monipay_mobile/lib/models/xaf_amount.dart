/// Montant en XAF (franc CFA), toujours manipulé comme un entier.
///
/// Le backend renvoie les montants sous forme de chaînes décimales
/// (`"25000"`). On ne convertit jamais en `double` : les calculs monétaires
/// restent entiers et le serveur reste l'unique source de vérité.
class XafAmount implements Comparable<XafAmount> {
  const XafAmount(this.value);

  final int value;

  static final RegExp _integerPattern = RegExp(r'^\d+$');

  factory XafAmount.parse(Object? raw) {
    final parsed = tryParse(raw);
    if (parsed == null) {
      throw const FormatException('Montant XAF invalide.');
    }
    return parsed;
  }

  /// Accepte un entier JSON ou une chaîne d'entiers, sans décimale.
  static XafAmount? tryParse(Object? raw) {
    if (raw is int) {
      return raw < 0 ? null : XafAmount(raw);
    }
    if (raw is String) {
      final trimmed = raw.trim();
      if (!_integerPattern.hasMatch(trimmed)) {
        return null;
      }
      final value = int.tryParse(trimmed);
      return value == null ? null : XafAmount(value);
    }
    return null;
  }

  /// Lit un montant saisi par l'utilisateur, en tolérant les espaces.
  static XafAmount? tryParseUserInput(String raw) {
    return tryParse(raw.replaceAll(RegExp(r'[\s\u00A0._]'), ''));
  }

  bool get isPositive => value > 0;

  /// Valeur à envoyer à l'API, sous forme de chaîne entière.
  String get apiValue => value.toString();

  /// Valeur lisible, par exemple `125 000 FCFA`.
  String get display => '${_groupThousands(value)} FCFA';

  static String _groupThousands(int value) {
    final digits = value.toString();
    final buffer = StringBuffer();
    for (var index = 0; index < digits.length; index++) {
      if (index > 0 && (digits.length - index) % 3 == 0) {
        buffer.write(' ');
      }
      buffer.write(digits[index]);
    }
    return buffer.toString();
  }

  @override
  int compareTo(XafAmount other) => value.compareTo(other.value);

  @override
  bool operator ==(Object other) => other is XafAmount && other.value == value;

  @override
  int get hashCode => value.hashCode;

  @override
  String toString() => display;
}

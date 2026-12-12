import 'dart:math';

/// Génère une clé d'idempotence de 32 caractères hexadécimaux.
///
/// La même clé doit être réutilisée si l'utilisateur réessaie la même
/// opération après une coupure réseau.
String newIdempotencyKey() {
  final random = Random.secure();
  final buffer = StringBuffer();
  for (var index = 0; index < 16; index++) {
    buffer.write(random.nextInt(256).toRadixString(16).padLeft(2, '0'));
  }
  return buffer.toString();
}

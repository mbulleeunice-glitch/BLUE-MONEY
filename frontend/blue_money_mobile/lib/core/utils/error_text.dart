import 'package:blue_money_mobile/core/errors/api_exception.dart';

/// Message lisible pour l'utilisateur final.
///
/// Les messages renvoyés par le backend sont déjà rédigés en français : on les
/// affiche tels quels.
String describeError(Object error) {
  if (error is ApiException) {
    return error.message;
  }
  if (error is FormatException) {
    return error.message;
  }
  return 'Une erreur inattendue est survenue.';
}

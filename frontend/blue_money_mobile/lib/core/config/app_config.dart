abstract final class AppConfig {
  /// URL du backend BLUE-MONEY, sans slash final.
  ///
  /// Valeur par défaut : émulateur Android.
  /// Téléphone réel : lancer avec
  ///   flutter run --dart-define=API_BASE_URL=http://192.168.1.42:5000
  static const String apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:5000',
  );
}

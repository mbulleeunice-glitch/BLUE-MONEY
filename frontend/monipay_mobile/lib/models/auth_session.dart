class AuthSession {
  const AuthSession({required this.accessToken, required this.displayName});

  final String accessToken;
  final String displayName;

  factory AuthSession.fromJson(Map<String, dynamic> json) {
    final accessToken = json['accessToken'];
    final displayName = json['displayName'];

    if (accessToken is! String || displayName is! String) {
      throw const FormatException('Réponse de connexion invalide.');
    }

    return AuthSession(accessToken: accessToken, displayName: displayName);
  }
}

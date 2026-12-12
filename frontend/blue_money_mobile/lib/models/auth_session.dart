class AuthUser {
  const AuthUser({required this.fullName, required this.phone});

  final String fullName;
  final String phone;

  factory AuthUser.fromJson(Map<String, dynamic> json) {
    final fullName = json['full_name'];
    final phone = json['phone'];
    if (fullName is! String || phone is! String) {
      throw const FormatException('Utilisateur invalide reçu du serveur.');
    }
    return AuthUser(fullName: fullName, phone: phone);
  }
}

/// Session renvoyée par `/auth/login`, `/auth/register` ou `/auth/me`.
class AuthSession {
  const AuthSession({
    required this.token,
    required this.user,
    required this.roles,
  });

  final String token;
  final AuthUser user;
  final List<String> roles;

  bool get isAgent => hasAgentRole(roles);

  bool get isAdmin => roles.contains('ADMIN');

  static bool hasAgentRole(Iterable<String> roles) {
    return roles.contains('AGENT') || roles.contains('ADMIN');
  }

  factory AuthSession.fromJson(
    Map<String, dynamic> json, {
    String? fallbackToken,
  }) {
    final rawToken = json['token'];
    final token = rawToken is String && rawToken.isNotEmpty
        ? rawToken
        : fallbackToken;
    if (token == null || token.isEmpty) {
      throw const FormatException('Token de session manquant.');
    }

    final user = json['user'];
    if (user is! Map<String, dynamic>) {
      throw const FormatException('Utilisateur manquant dans la réponse.');
    }

    final rawRoles = json['roles'];
    final roles = rawRoles is List
        ? rawRoles.whereType<String>().toList(growable: false)
        : const <String>[];

    return AuthSession(
      token: token,
      user: AuthUser.fromJson(user),
      roles: roles,
    );
  }
}

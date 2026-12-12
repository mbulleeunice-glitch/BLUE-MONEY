import 'package:blue_money_mobile/models/auth_session.dart';

/// Session en mémoire de l'application.
///
/// Le prototype ne persiste pas le token : une fermeture complète de
/// l'application demande une nouvelle connexion.
class AppSession {
  AppSession._();

  static final AppSession instance = AppSession._();

  AuthSession? _current;

  AuthSession? get current => _current;

  AuthUser? get user => _current?.user;

  String? get token => _current?.token;

  bool get isAuthenticated => _current != null;

  bool get isAgent => _current?.isAgent ?? false;

  void start(AuthSession session) {
    _current = session;
  }

  void updateUser(AuthUser user) {
    final current = _current;
    if (current == null) {
      return;
    }
    _current = AuthSession(
      token: current.token,
      user: user,
      roles: current.roles,
    );
  }

  void clear() {
    _current = null;
  }
}

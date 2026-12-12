import 'package:blue_money_mobile/models/auth_session.dart';
import 'package:blue_money_mobile/services/api_service.dart';

class AuthService {
  AuthService({ApiService? apiService}) : _api = apiService ?? ApiService();

  final ApiService _api;

  Future<AuthSession> login({
    required String phone,
    required String password,
  }) async {
    final response = await _api.post(
      '/auth/login',
      body: {'phone': phone.trim(), 'password': password},
    );
    return AuthSession.fromJson(response);
  }

  Future<AuthSession> register({
    required String fullName,
    required String phone,
    required String password,
    String? email,
  }) async {
    final trimmedEmail = email?.trim();
    final response = await _api.post(
      '/auth/register',
      body: {
        'full_name': fullName.trim(),
        'phone': phone.trim(),
        'password': password,
        if (trimmedEmail != null && trimmedEmail.isNotEmpty)
          'email': trimmedEmail,
      },
    );
    return AuthSession.fromJson(response);
  }

  /// Vérifie qu'un token mémorisé est encore valide.
  Future<AuthSession> fetchProfile(String token) async {
    final response = await ApiService(token: token).get('/auth/me');
    return AuthSession.fromJson(response, fallbackToken: token);
  }

  Future<void> logout(String token) async {
    await ApiService(token: token).post('/auth/logout');
  }
}

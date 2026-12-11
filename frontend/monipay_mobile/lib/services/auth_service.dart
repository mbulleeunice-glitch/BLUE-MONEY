import 'package:monipay_mobile/models/auth_session.dart';
import 'package:monipay_mobile/services/api_service.dart';

class AuthService {
  AuthService({ApiService? apiService})
    : _apiService = apiService ?? const ApiService();

  final ApiService _apiService;

  Future<AuthSession> login({
    required String username,
    required String password,
  }) async {
    final response = await _apiService.post(
      'auth/login',
      body: {'username': username, 'password': password},
      mockResponse: {'accessToken': 'demo-token', 'displayName': username},
    );
    return AuthSession.fromJson(response);
  }
}

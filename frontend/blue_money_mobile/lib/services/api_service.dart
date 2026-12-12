import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:blue_money_mobile/core/config/app_config.dart';
import 'package:blue_money_mobile/core/errors/api_exception.dart';

/// Client HTTP minimal du backend BLUE-MONEY.
///
/// Aucun paquet externe : `dart:io` suffit pour un client mobile. Le token
/// Bearer est optionnel et n'est envoyé que sur les routes protégées.
class ApiService {
  ApiService({String? token}) : _token = token;

  final String? _token;

  static final String _baseUrl = AppConfig.apiBaseUrl.replaceAll(
    RegExp(r'/+$'),
    '',
  );

  Future<Map<String, dynamic>> get(String path, {Map<String, String>? query}) {
    return _request('GET', path, query: query);
  }

  Future<Map<String, dynamic>> post(String path, {Object? body}) {
    return _request('POST', path, body: body);
  }

  Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, String>? query,
    Object? body,
  }) async {
    final normalized = path.startsWith('/') ? path.substring(1) : path;
    var uri = Uri.parse('$_baseUrl/$normalized');
    if (query != null && query.isNotEmpty) {
      uri = uri.replace(queryParameters: query);
    }

    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 15);

    try {
      final request =
          await (method == 'GET' ? client.getUrl(uri) : client.postUrl(uri))
              .timeout(const Duration(seconds: 20));
      request.headers
        ..set(HttpHeaders.acceptHeader, ContentType.json.mimeType)
        ..contentType = ContentType.json;
      if (_token != null && _token.isNotEmpty) {
        request.headers.set(HttpHeaders.authorizationHeader, 'Bearer $_token');
      }
      if (body != null) {
        request.write(jsonEncode(body));
      }

      final response = await request.close().timeout(
        const Duration(seconds: 30),
      );
      final rawBody = await response.transform(utf8.decoder).join();
      final decoded = _decodeObject(rawBody);

      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw _errorFrom(response.statusCode, decoded);
      }

      return decoded;
    } on SocketException {
      throw const ApiException(
        "Connexion au serveur impossible. Vérifie l'adresse du backend et le réseau.",
      );
    } on HandshakeException {
      throw const ApiException(
        'Connexion sécurisée impossible avec le serveur.',
      );
    } on TimeoutException {
      throw const ApiException(
        'Le serveur ne répond pas. Réessaie dans un instant.',
      );
    } finally {
      client.close(force: true);
    }
  }

  static Map<String, dynamic> _decodeObject(String rawBody) {
    if (rawBody.isEmpty) {
      return <String, dynamic>{};
    }
    try {
      final decoded = jsonDecode(rawBody);
      if (decoded is Map<String, dynamic>) {
        return decoded;
      }
    } on FormatException {
      // Réponse non JSON : on la signale plus bas.
    }
    throw const FormatException('Réponse du serveur illisible.');
  }

  static ApiException _errorFrom(int statusCode, Map<String, dynamic> decoded) {
    final error = decoded['error'];
    if (error is Map<String, dynamic>) {
      final code = error['code'];
      final message = error['message'];
      return ApiException(
        message is String && message.isNotEmpty
            ? message
            : 'La requête a échoué ($statusCode).',
        statusCode: statusCode,
        code: code is String ? code : null,
      );
    }
    return ApiException(
      'La requête a échoué ($statusCode).',
      statusCode: statusCode,
    );
  }
}

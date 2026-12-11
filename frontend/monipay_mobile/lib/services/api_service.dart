import 'dart:convert';
import 'dart:io';

import 'package:monipay_mobile/core/config/app_config.dart';
import 'package:monipay_mobile/core/errors/api_exception.dart';

class ApiService {
  const ApiService();

  Future<Map<String, dynamic>> get(
    String path, {
    required Map<String, dynamic> mockResponse,
  }) {
    if (AppConfig.useMockData) {
      return Future.value(mockResponse);
    }
    return _request('GET', path);
  }

  Future<Map<String, dynamic>> post(
    String path, {
    required Map<String, dynamic> body,
    required Map<String, dynamic> mockResponse,
  }) {
    if (AppConfig.useMockData) {
      return Future.value(mockResponse);
    }
    return _request('POST', path, body: body);
  }

  Future<Map<String, dynamic>> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
  }) async {
    final uri = Uri.parse('${AppConfig.apiBaseUrl}/$path');
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 15);

    try {
      final request = method == 'GET'
          ? await client.getUrl(uri)
          : await client.postUrl(uri);
      request.headers
        ..set(HttpHeaders.acceptHeader, ContentType.json.mimeType)
        ..contentType = ContentType.json;
      if (body != null) {
        request.write(jsonEncode(body));
      }

      final response = await request.close().timeout(
        const Duration(seconds: 30),
      );
      final responseBody = await response.transform(utf8.decoder).join();

      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw ApiException(
          responseBody.isEmpty ? 'La requête API a échoué.' : responseBody,
          statusCode: response.statusCode,
        );
      }
      if (responseBody.isEmpty) {
        return <String, dynamic>{};
      }

      final decoded = jsonDecode(responseBody);
      if (decoded is Map<String, dynamic>) {
        return decoded;
      }
      throw const FormatException('La réponse API doit être un objet JSON.');
    } finally {
      client.close(force: true);
    }
  }
}

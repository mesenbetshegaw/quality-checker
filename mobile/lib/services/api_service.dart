import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../core/constants.dart';
import '../core/result.dart';
import '../models/feedback.dart';
import '../models/prediction.dart';

class ApiUnavailableException implements Exception {
  const ApiUnavailableException(this.message);

  final String message;

  @override
  String toString() => message;
}

class ApiService {
  ApiService({String? baseUrl}) : baseUrl = baseUrl ?? _configuredBaseUrl();
  final String baseUrl;

  static String _configuredBaseUrl() {
    const configured = String.fromEnvironment('ETHIOGUARD_API_BASE_URL');
    if (configured.isNotEmpty) return configured;
    if (kIsWeb || defaultTargetPlatform == TargetPlatform.windows) {
      return 'http://127.0.0.1:8000';
    }
    if (defaultTargetPlatform == TargetPlatform.android) {
      return AppConstants.defaultApiBaseUrl;
    }
    return 'http://127.0.0.1:8000';
  }

  Future<bool> submitFeedback(FeedbackSubmission feedback) async {
    final response = await http
        .post(
          Uri.parse('$baseUrl/feedback'),
          headers: {'content-type': 'application/json'},
          body: jsonEncode(feedback.toJson()),
        )
        .timeout(const Duration(seconds: 10));
    return response.statusCode >= 200 && response.statusCode < 300;
  }

  Future<Prediction> predictImage({
    required DetectionMode mode,
    required String imagePath,
    required Uint8List imageBytes,
    Duration timeout = const Duration(seconds: 45),
  }) async {
    late final http.Response response;
    try {
      response = await http
          .post(
          Uri.parse('$baseUrl/predict?mode=${mode.name}'),
          headers: {'content-type': 'application/octet-stream'},
          body: imageBytes,
        )
          .timeout(timeout);
    } on TimeoutException catch (error) {
      throw ApiUnavailableException(
          'The analysis API did not respond in time: $error');
    } on http.ClientException catch (error) {
      throw ApiUnavailableException('The analysis API could not be reached: $error');
    }

    final Object? payload;
    try {
      payload = jsonDecode(response.body);
    } on FormatException catch (error) {
      throw FormatException('The scan service returned invalid JSON: $error');
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final detail = payload is Map<String, dynamic>
          ? payload['detail']?.toString()
          : null;
      throw Exception(detail ?? 'Image scan failed (${response.statusCode}).');
    }
    if (payload is! Map<String, dynamic> || payload['score'] is! num) {
      throw const FormatException(
          'The scan service returned an invalid result.');
    }
    return Prediction.fromApiJson(
      mode: mode,
      imagePath: imagePath,
      json: payload,
    );
  }
}

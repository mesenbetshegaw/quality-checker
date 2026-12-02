import 'dart:typed_data';

import '../core/result.dart';
import '../models/prediction.dart';
import 'api_service.dart';

class InferenceService {
  final ApiService _api = ApiService();

  Future<Prediction> predict({
    required DetectionMode mode,
    required String imagePath,
    required Uint8List imageBytes,
  }) =>
      _api.predictImage(
        mode: mode,
        imagePath: imagePath,
        imageBytes: imageBytes,
      );
}

import 'package:ethio_guard/core/result.dart';
import 'package:ethio_guard/models/prediction.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('parses visual evidence, security review, and Grad-CAM regions', () {
    final prediction = Prediction.fromApiJson(
      mode: DetectionMode.birr,
      imagePath: 'scan.jpg',
      json: {
        'score': 0.91,
        'confidence': 0.91,
        'label': 'genuine',
        'visual_evidence': ['Image texture and edges were measured.'],
        'security_features': [
          {
            'name': 'Governor / National Bank signature',
            'status': 'not_verified',
            'detail': 'No registered reference was supplied.',
          },
        ],
        'influential_regions': [
          {
            'name': 'upper left',
            'x': 0.0,
            'y': 0.0,
            'width': 0.25,
            'height': 0.25,
            'intensity': 0.8,
          },
        ],
        'anomaly_regions': [],
        'gradcam_image': 'data:image/jpeg;base64,AA==',
        'explanation': 'Model output explanation.',
        'limitations': ['Confidence is not calibrated.'],
        'image_quality': {
          'width': 1280,
          'height': 1280,
          'high_resolution_input': true,
          'sharpness_laplacian_variance': 24.5,
          'edge_density': 0.12,
          'rgb_mean': [90.0, 100.0, 110.0],
          'rgb_standard_deviation': [20.0, 21.0, 22.0],
          'rgb_histogram_8_bin': [
            [0.1, 0.1, 0.1, 0.1, 0.1, 0.2, 0.2, 0.1],
            [0.1, 0.1, 0.1, 0.1, 0.1, 0.2, 0.2, 0.1],
            [0.1, 0.1, 0.1, 0.1, 0.1, 0.2, 0.2, 0.1],
          ],
        },
      },
    );

    final result = prediction.toResult();
    expect(result.label, ResultLabel.genuine);
    expect(result.securityFeatures.single.status, 'not_verified');
    expect(result.influentialRegions.single.name, 'upper left');
    expect(result.gradCamDataUrl, startsWith('data:image/jpeg;base64,'));
    expect(result.imageQuality?.rgbHistogram, hasLength(3));
    expect(result.usesDetailedAnalysis, isTrue);
  });

  test('rejects classifier scores outside the probability range', () {
    expect(
      () => Prediction.fromApiJson(
        mode: DetectionMode.birr,
        imagePath: 'scan.jpg',
        json: {'score': 1.1},
      ),
      throwsFormatException,
    );
  });
}

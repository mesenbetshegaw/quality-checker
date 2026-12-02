enum DetectionMode { birr, food }

enum ResultLabel { genuine, counterfeit, good, spoiled }

class SecurityFeatureReview {
  const SecurityFeatureReview({
    required this.name,
    required this.status,
    required this.detail,
  });

  final String name;
  final String status;
  final String detail;

  String get statusLabel {
    switch (status) {
      case 'partially_observed':
        return 'Partially observed';
      case 'candidate_anomalies_only':
        return 'Anomaly signal only';
      case 'not_verified':
        return 'Not verified';
      default:
        return status;
    }
  }
}

class InfluentialRegion {
  const InfluentialRegion({
    required this.name,
    required this.x,
    required this.y,
    required this.width,
    required this.height,
    required this.value,
  });

  final String name;
  final double x;
  final double y;
  final double width;
  final double height;
  final double value;
}

class ImageQuality {
  const ImageQuality({
    required this.width,
    required this.height,
    required this.highResolutionInput,
    required this.sharpness,
    required this.edgeDensity,
    required this.rgbMean,
    required this.rgbStandardDeviation,
    required this.rgbHistogram,
  });

  final int width;
  final int height;
  final bool highResolutionInput;
  final double sharpness;
  final double edgeDensity;
  final List<double> rgbMean;
  final List<double> rgbStandardDeviation;
  final List<List<double>> rgbHistogram;
}

class DetectionResult {
  const DetectionResult({
    required this.mode,
    required this.score,
    required this.label,
    required this.imagePath,
    this.confidenceScore,
    this.visualEvidence = const [],
    this.securityFeatures = const [],
    this.influentialRegions = const [],
    this.anomalyRegions = const [],
    this.gradCamDataUrl,
    this.explanation,
    this.limitations = const [],
    this.imageQuality,
    this.usesDetailedAnalysis = false,
  });

  final DetectionMode mode;
  final double score;
  final ResultLabel label;
  final String imagePath;
  final double? confidenceScore;
  final List<String> visualEvidence;
  final List<SecurityFeatureReview> securityFeatures;
  final List<InfluentialRegion> influentialRegions;
  final List<InfluentialRegion> anomalyRegions;
  final String? gradCamDataUrl;
  final String? explanation;
  final List<String> limitations;
  final ImageQuality? imageQuality;
  final bool usesDetailedAnalysis;

  double get confidence =>
      confidenceScore ?? (score >= 0.5 ? score : 1 - score);

  String get displayLabel {
    switch (label) {
      case ResultLabel.genuine:
        return 'Genuine Birr';
      case ResultLabel.counterfeit:
        return 'Counterfeit Birr';
      case ResultLabel.good:
        return 'Good food';
      case ResultLabel.spoiled:
        return 'Spoiled food';
    }
  }
}

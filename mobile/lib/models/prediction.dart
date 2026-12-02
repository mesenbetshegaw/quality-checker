import '../core/result.dart';

class Prediction {
  const Prediction({
    required this.mode,
    required this.score,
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

  factory Prediction.fromApiJson({
    required DetectionMode mode,
    required String imagePath,
    required Map<String, dynamic> json,
  }) {
    final score = json['score'];
    if (score is! num || score < 0 || score > 1) {
      throw const FormatException('The scan service returned an invalid score.');
    }

    final confidence = json['confidence'];
    final gradCamImage = json['gradcam_image'];
    if (confidence != null && confidence is! num) {
      throw const FormatException(
          'The scan service returned an invalid confidence score.');
    }
    if (gradCamImage != null && gradCamImage is! String) {
      throw const FormatException(
          'The scan service returned an invalid Grad-CAM image.');
    }

    return Prediction(
      mode: mode,
      score: score.toDouble(),
      imagePath: imagePath,
      confidenceScore: (confidence as num?)?.toDouble(),
      visualEvidence: _parseStrings(json['visual_evidence']),
      securityFeatures: _parseFeatures(json['security_features']),
      influentialRegions:
          _parseRegions(json['influential_regions'], 'intensity'),
      anomalyRegions: _parseRegions(json['anomaly_regions'], 'score'),
      gradCamDataUrl: gradCamImage as String?,
      explanation: _optionalString(json['explanation'], 'explanation'),
      limitations: _parseStrings(json['limitations']),
      imageQuality: _parseImageQuality(json['image_quality']),
      usesDetailedAnalysis: true,
    );
  }

  ResultLabel get label {
    if (mode == DetectionMode.birr) {
      return score >= 0.5 ? ResultLabel.genuine : ResultLabel.counterfeit;
    }
    return score >= 0.5 ? ResultLabel.good : ResultLabel.spoiled;
  }

  DetectionResult toResult() => DetectionResult(
        mode: mode,
        score: score,
        label: label,
        imagePath: imagePath,
        confidenceScore: confidenceScore,
        visualEvidence: visualEvidence,
        securityFeatures: securityFeatures,
        influentialRegions: influentialRegions,
        anomalyRegions: anomalyRegions,
        gradCamDataUrl: gradCamDataUrl,
        explanation: explanation,
        limitations: limitations,
        imageQuality: imageQuality,
        usesDetailedAnalysis: usesDetailedAnalysis,
      );
}

List<String> _parseStrings(Object? value) {
  if (value == null) return const [];
  if (value is! List) {
    throw const FormatException('The scan service returned invalid evidence.');
  }
  return value.map((item) {
    if (item is! String) {
      throw const FormatException(
          'The scan service returned invalid evidence.');
    }
    return item;
  }).toList(growable: false);
}

String? _optionalString(Object? value, String field) {
  if (value == null) return null;
  if (value is! String) {
    throw FormatException('The scan service returned an invalid $field.');
  }
  return value;
}

List<SecurityFeatureReview> _parseFeatures(Object? value) {
  if (value == null) return const [];
  if (value is! List) {
    throw const FormatException(
        'The scan service returned invalid security-feature results.');
  }
  return value.map((item) {
    if (item is! Map<String, dynamic> ||
        item['name'] is! String ||
        item['status'] is! String ||
        item['detail'] is! String) {
      throw const FormatException(
          'The scan service returned an invalid security-feature result.');
    }
    return SecurityFeatureReview(
      name: item['name'] as String,
      status: item['status'] as String,
      detail: item['detail'] as String,
    );
  }).toList(growable: false);
}

List<InfluentialRegion> _parseRegions(Object? value, String valueKey) {
  if (value == null) return const [];
  if (value is! List) {
    throw const FormatException('The scan service returned invalid regions.');
  }
  return value.map((item) {
    if (item is! Map<String, dynamic> ||
        item['name'] is! String ||
        item['x'] is! num ||
        item['y'] is! num ||
        item['width'] is! num ||
        item['height'] is! num ||
        item[valueKey] is! num) {
      throw const FormatException(
          'The scan service returned an invalid image region.');
    }
    return InfluentialRegion(
      name: item['name'] as String,
      x: (item['x'] as num).toDouble(),
      y: (item['y'] as num).toDouble(),
      width: (item['width'] as num).toDouble(),
      height: (item['height'] as num).toDouble(),
      value: (item[valueKey] as num).toDouble(),
    );
  }).toList(growable: false);
}

ImageQuality? _parseImageQuality(Object? value) {
  if (value == null) return null;
  if (value is! Map<String, dynamic> ||
      value['width'] is! int ||
      value['height'] is! int ||
      value['high_resolution_input'] is! bool ||
      value['sharpness_laplacian_variance'] is! num ||
      value['edge_density'] is! num) {
    throw const FormatException(
        'The scan service returned invalid image-quality measurements.');
  }

  List<double> parseChannelValues(Object? channels) {
    if (channels is! List || channels.length != 3 || channels.any((item) => item is! num)) {
      throw const FormatException(
          'The scan service returned invalid color measurements.');
    }
    return channels.map((item) => (item as num).toDouble()).toList();
  }

  final histogram = value['rgb_histogram_8_bin'];
  if (histogram is! List || histogram.length != 3) {
    throw const FormatException(
        'The scan service returned invalid color-distribution data.');
  }
  final parsedHistogram = histogram.map((channel) {
    if (channel is! List ||
        channel.length != 8 ||
        channel.any((item) => item is! num)) {
      throw const FormatException(
          'The scan service returned invalid color-distribution data.');
    }
    return channel.map((item) => (item as num).toDouble()).toList();
  }).toList();

  return ImageQuality(
    width: value['width'] as int,
    height: value['height'] as int,
    highResolutionInput: value['high_resolution_input'] as bool,
    sharpness: (value['sharpness_laplacian_variance'] as num).toDouble(),
    edgeDensity: (value['edge_density'] as num).toDouble(),
    rgbMean: parseChannelValues(value['rgb_mean']),
    rgbStandardDeviation:
        parseChannelValues(value['rgb_standard_deviation']),
    rgbHistogram: parsedHistogram,
  );
}

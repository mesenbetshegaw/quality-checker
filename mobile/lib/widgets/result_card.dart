import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import '../core/result.dart';
import 'confidence_bar.dart';

class ResultCard extends StatelessWidget {
  const ResultCard({required this.result, super.key});
  final DetectionResult result;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Icon(
                result.label == ResultLabel.counterfeit ||
                        result.label == ResultLabel.spoiled
                    ? Icons.warning_amber
                    : Icons.verified,
                size: 56,
                color: result.label == ResultLabel.counterfeit ||
                        result.label == ResultLabel.spoiled
                    ? Colors.orange
                    : Colors.green,
              ),
              const SizedBox(height: 12),
              Text(
                result.displayLabel,
                style: Theme.of(context).textTheme.headlineSmall,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 20),
              ConfidenceBar(value: result.confidence),
              Text(
                'Model confidence: ${(result.confidence * 100).toStringAsFixed(1)}%',
                textAlign: TextAlign.center,
              ),
              if (result.explanation != null) ...[
                const SizedBox(height: 20),
                _sectionTitle(context, 'Why this result'),
                Text(result.explanation!),
              ],
              if (result.imageQuality case final quality?) ...[
                const SizedBox(height: 20),
                _sectionTitle(context, 'Image analysis'),
                Text(
                  '${quality.width} × ${quality.height} pixels'
                  '${quality.highResolutionInput ? ' · high-resolution input' : ' · limited detail for micro-print'}',
                ),
                Text(
                  'Sharpness: ${quality.sharpness.toStringAsFixed(1)}'
                  ' · Edge density: ${(quality.edgeDensity * 100).toStringAsFixed(1)}%',
                ),
                Text(
                  'RGB channel means: ${quality.rgbMean.map((value) => value.toStringAsFixed(0)).join(' / ')}'
                  ' · texture/color measurements can change with lighting.',
                ),
              ],
              if (result.visualEvidence.isNotEmpty) ...[
                const SizedBox(height: 20),
                _sectionTitle(context, 'Visual evidence'),
                ...result.visualEvidence.map(
                  (item) => _bullet(context, item),
                ),
              ],
              if (result.gradCamDataUrl != null &&
                  result.gradCamDataUrl!.contains(',')) ...[
                const SizedBox(height: 20),
                _sectionTitle(context, 'Grad-CAM attention map'),
                const Text(
                  'Warm colors show image areas that influenced the classifier most; they do not prove a specific feature is genuine or counterfeit.',
                ),
                const SizedBox(height: 8),
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: Image.memory(
                    base64Decode(result.gradCamDataUrl!.split(',').last),
                    fit: BoxFit.contain,
                    errorBuilder: (_, __, ___) => const Text(
                      'The attention visualization could not be displayed.',
                    ),
                  ),
                ),
              ],
              if (result.influentialRegions.isNotEmpty) ...[
                const SizedBox(height: 16),
                _sectionTitle(context, 'Regions influencing the decision'),
                ...result.influentialRegions.map(
                  (region) => _bullet(
                    context,
                    '${region.name} area · normalized Grad-CAM intensity ${region.value.toStringAsFixed(2)}',
                  ),
                ),
              ],
              if (result.anomalyRegions.isNotEmpty) ...[
                const SizedBox(height: 16),
                _sectionTitle(context, 'Unusual visual regions'),
                ...result.anomalyRegions.map(
                  (region) => _bullet(
                    context,
                    '${region.name} area · relative texture/edge anomaly signal ${region.value.toStringAsFixed(2)} (not a counterfeit probability)',
                  ),
                ),
              ],
              if (result.securityFeatures.isNotEmpty) ...[
                const SizedBox(height: 20),
                _sectionTitle(context, 'Security-feature review'),
                ...result.securityFeatures.map(
                  (feature) => Padding(
                    padding: const EdgeInsets.only(top: 10),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          '${feature.name} · ${feature.statusLabel}',
                          style: Theme.of(context).textTheme.titleSmall,
                        ),
                        Text(feature.detail),
                      ],
                    ),
                  ),
                ),
              ],
              if (result.limitations.isNotEmpty) ...[
                const SizedBox(height: 20),
                _sectionTitle(context, 'Important limitations'),
                ...result.limitations.map((item) => _bullet(context, item)),
              ],
            ],
          ),
        ),
      );

  Widget _sectionTitle(BuildContext context, String title) => Padding(
        padding: const EdgeInsets.only(bottom: 8),
        child: Text(title, style: Theme.of(context).textTheme.titleMedium),
      );

  Widget _bullet(BuildContext context, String text) => Padding(
        padding: const EdgeInsets.only(bottom: 6),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('•  '),
            Expanded(child: Text(text)),
          ],
        ),
      );
}

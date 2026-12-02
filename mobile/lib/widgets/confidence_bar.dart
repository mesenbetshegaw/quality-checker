import 'package:material_ui/material_ui.dart';

class ConfidenceBar extends StatelessWidget {
  const ConfidenceBar({required this.value, super.key});
  final double value;

  @override
  Widget build(BuildContext context) =>
      Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        LinearProgressIndicator(
            value: value.clamp(0, 1),
            minHeight: 10,
            borderRadius: BorderRadius.circular(8)),
        const SizedBox(height: 6),
        Text('${(value * 100).round()}% confidence',
            textAlign: TextAlign.center),
      ]);
}

import 'package:material_ui/material_ui.dart';
import '../core/result.dart';

class ModeSelector extends StatelessWidget {
  const ModeSelector({required this.value, required this.onChanged, super.key});
  final DetectionMode value;
  final ValueChanged<DetectionMode> onChanged;

  @override
  Widget build(BuildContext context) => SegmentedButton<DetectionMode>(
        segments: const [
          ButtonSegment(
              value: DetectionMode.birr,
              label: Text('Birr'),
              icon: Icon(Icons.payments)),
          ButtonSegment(
              value: DetectionMode.food,
              label: Text('Food'),
              icon: Icon(Icons.restaurant)),
        ],
        selected: {value},
        onSelectionChanged: (set) => onChanged(set.first),
      );
}

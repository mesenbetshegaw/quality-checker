import 'package:material_ui/material_ui.dart';

import '../core/result.dart';
import '../widgets/result_card.dart';
import 'feedback_screen.dart';

class ResultScreen extends StatelessWidget {
  const ResultScreen({required this.result, super.key});

  final DetectionResult result;

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Result')),
        body: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            ResultCard(result: result),
            if (result.mode == DetectionMode.birr) ...[
              const SizedBox(height: 12),
              const Text(
                'This is an experimental screening aid, not an official '
                'authentication decision. Check the note with a bank or '
                'trusted reference, especially when any feature is marked '
                'not verified.',
                textAlign: TextAlign.center,
              ),
            ],
            const SizedBox(height: 20),
            FilledButton(
              onPressed: () => Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => FeedbackScreen(result: result),
                ),
              ),
              child: const Text('Give feedback'),
            ),
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: () => Navigator.popUntil(
                context,
                (route) => route.isFirst,
              ),
              child: const Text('Scan another'),
            ),
          ],
        ),
      );
}

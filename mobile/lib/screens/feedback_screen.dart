import 'package:material_ui/material_ui.dart';
import '../core/result.dart';
import '../models/feedback.dart';
import '../services/api_service.dart';

class FeedbackScreen extends StatefulWidget {
  const FeedbackScreen({required this.result, super.key});
  final DetectionResult result;
  @override
  State<FeedbackScreen> createState() => _FeedbackScreenState();
}

class _FeedbackScreenState extends State<FeedbackScreen> {
  bool? correct;
  final comment = TextEditingController();
  bool sending = false;
  Future<void> submit() async {
    if (correct == null) return;
    setState(() => sending = true);
    try {
      await ApiService().submitFeedback(FeedbackSubmission(
          mode: widget.result.mode.name,
          prediction: widget.result.displayLabel,
          correct: correct!,
          comment: comment.text));
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Thank you for your feedback')));
        Navigator.pop(context);
      }
    } catch (_) {
      if (mounted)
        ScaffoldMessenger.of(context).showSnackBar(const SnackBar(
            content:
                Text('Feedback could not be sent. You can try again later.')));
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
      appBar: AppBar(title: const Text('Feedback')),
      body: Padding(
          padding: const EdgeInsets.all(24),
          child:
              Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text('Was this result correct?',
                style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 12),
            SegmentedButton<bool>(
                segments: const [
                  ButtonSegment(value: true, label: Text('Yes')),
                  ButtonSegment(value: false, label: Text('No'))
                ],
                selected: correct == null ? {} : {correct!},
                onSelectionChanged: (set) =>
                    setState(() => correct = set.first)),
            const SizedBox(height: 20),
            TextField(
                controller: comment,
                maxLines: 3,
                decoration: const InputDecoration(
                    labelText: 'Optional comment',
                    border: OutlineInputBorder())),
            const Spacer(),
            FilledButton(
                onPressed: sending ? null : submit,
                child: Text(sending ? 'Sending…' : 'Submit'))
          ])));
  @override
  void dispose() {
    comment.dispose();
    super.dispose();
  }
}

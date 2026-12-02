import '../models/feedback.dart';

/// A small in-memory queue keeps feedback optional and never blocks inference.
class StorageService {
  final List<FeedbackSubmission> _pending = <FeedbackSubmission>[];
  List<FeedbackSubmission> get pending => List.unmodifiable(_pending);
  void add(FeedbackSubmission item) => _pending.add(item);
  void remove(FeedbackSubmission item) => _pending.remove(item);
}

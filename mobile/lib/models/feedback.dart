class FeedbackSubmission {
  const FeedbackSubmission({
    required this.mode,
    required this.prediction,
    required this.correct,
    this.comment,
  });

  final String mode;
  final String prediction;
  final bool correct;
  final String? comment;

  Map<String, dynamic> toJson() => {
        'mode': mode,
        'prediction': prediction,
        'correct': correct,
        if (comment != null && comment!.trim().isNotEmpty) 'comment': comment!.trim(),
      };
}

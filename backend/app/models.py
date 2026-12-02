from dataclasses import dataclass


@dataclass(frozen=True)
class FeedbackRecord:
    id: int
    mode: str
    prediction: str
    correct: bool
    comment: str | None
    created_at: str

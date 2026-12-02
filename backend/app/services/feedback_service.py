from __future__ import annotations

from datetime import datetime, timezone

from app.database import append_feedback
from app.schemas import FeedbackCreate, FeedbackResponse


def save_feedback(item: FeedbackCreate) -> FeedbackResponse:
    record = append_feedback(item, datetime.now(timezone.utc).isoformat())
    return FeedbackResponse(**record.__dict__)

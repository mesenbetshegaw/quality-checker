from pydantic import BaseModel, Field


class FeedbackCreate(BaseModel):
    mode: str = Field(min_length=1, max_length=20)
    prediction: str = Field(min_length=1, max_length=80)
    correct: bool
    comment: str | None = Field(default=None, max_length=1000)


class FeedbackResponse(FeedbackCreate):
    id: int

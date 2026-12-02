from fastapi import APIRouter
from app.schemas import FeedbackCreate, FeedbackResponse
from app.services.feedback_service import save_feedback

router = APIRouter(prefix='/feedback', tags=['feedback'])


@router.post('', response_model=FeedbackResponse, status_code=201)
def create_feedback(item: FeedbackCreate) -> FeedbackResponse:
    return save_feedback(item)

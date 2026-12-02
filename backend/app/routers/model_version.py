from fastapi import APIRouter
from app.config import MODEL_VERSION

router = APIRouter(prefix='/model', tags=['model'])


@router.get('/version')
def version() -> dict[str, str]:
    return {'version': MODEL_VERSION}

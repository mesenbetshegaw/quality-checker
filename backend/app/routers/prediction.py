from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from app.config import MODEL_VERSION
from app.services.prediction_service import analyze_image

router = APIRouter(tags=['prediction'])


@router.post('/predict')
async def predict(
    request: Request,
    mode: Literal['birr', 'food'] = Query(...),
) -> dict[str, Any]:
    image_bytes = await request.body()
    if not image_bytes:
        raise HTTPException(status_code=400, detail='Choose an image to scan.')
    if len(image_bytes) > 12 * 1024 * 1024:
        raise HTTPException(status_code=413, detail='The image must be smaller than 12 MB.')

    try:
        result = await run_in_threadpool(analyze_image, mode, image_bytes)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    result['model_version'] = MODEL_VERSION
    return result

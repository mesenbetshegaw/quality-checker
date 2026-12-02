from fastapi import APIRouter, HTTPException

from app.database import database_is_ready

router = APIRouter(tags=['health'])


@router.get('/health')
def health() -> dict[str, str]:
    try:
        database_is_ready()
    except Exception as error:
        raise HTTPException(status_code=503, detail='PostgreSQL is unavailable.') from error
    return {'status': 'ok', 'database': 'connected'}

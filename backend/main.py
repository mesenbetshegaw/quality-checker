from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import initialize_database
from app.routers.feedback import router as feedback_router
from app.routers.health import router as health_router
from app.routers.model_version import router as model_router
from app.routers.prediction import router as prediction_router

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        initialize_database()
    except Exception:
        # Image classification does not depend on PostgreSQL. Keep the API
        # available for scans while health checks and feedback report DB issues.
        logger.exception('PostgreSQL initialization failed; feedback storage is unavailable.')
    yield


app = FastAPI(title='EthioGuard API', version='2.0.0', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=['*'], allow_methods=['POST', 'GET'], allow_headers=['*'])
app.include_router(health_router)
app.include_router(model_router)
app.include_router(prediction_router)
app.include_router(feedback_router)

from fastapi import APIRouter

from app.api.internal.v1.queries import router as queries_router

internal_v1_router = APIRouter(prefix="/internal/v1")
internal_v1_router.include_router(queries_router)

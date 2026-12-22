import logging
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse

from app.api.internal.v1.router import internal_v1_router
from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.database import build_async_engine, build_session_factory, check_database_health
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx
from app.schemas.common import RootHealthResponse
from app.services.redis_client import check_redis_health
from app.services.storage import check_storage_health

REQUEST_ID_HEADER = "X-Request-ID"
MAX_REQUEST_ID_LENGTH = 128
logger = logging.getLogger(__name__)


def _resolve_request_id(incoming: str | None) -> str:
    if incoming:
        trimmed = incoming.strip()
        if trimmed and len(trimmed) <= MAX_REQUEST_ID_LENGTH:
            return trimmed
    return str(uuid.uuid4())


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the ResearchMate AI FastAPI application."""
    app_settings = settings or get_settings()
    configure_logging(service_name=app_settings.app_name, log_level=app_settings.log_level)

    docs_url = "/docs" if app_settings.is_development else None
    redoc_url = "/redoc" if app_settings.is_development else None
    openapi_url = "/openapi.json" if app_settings.is_development else None

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncIterator[None]:
        db_engine = build_async_engine(app_settings)
        app_instance.state.db_engine = db_engine
        app_instance.state.db_session_factory = (
            build_session_factory(db_engine) if db_engine is not None else None
        )
        try:
            yield
        finally:
            if db_engine is not None:
                await db_engine.dispose()

    application = FastAPI(
        title="ResearchMate AI Service",
        version=app_settings.app_version,
        description="Internal AI and RAG processing service for ResearchMate.",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )
    application.state.settings = app_settings
    application.state.db_engine = None
    application.state.db_session_factory = None

    @application.middleware("http")
    async def request_id_middleware(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = _resolve_request_id(request.headers.get(REQUEST_ID_HEADER))
        request.state.request_id = request_id
        token = request_id_ctx.set(request_id)
        try:
            response = await call_next(request)
        finally:
            request_id_ctx.reset(token)
        response.headers[REQUEST_ID_HEADER] = request_id
        return response

    register_exception_handlers(application)
    application.include_router(api_v1_router)
    application.include_router(internal_v1_router)

    @application.get("/health", response_model=RootHealthResponse, tags=["health"])
    async def root_health() -> RootHealthResponse:
        """Lightweight liveness endpoint suitable for container or local process checks."""
        return RootHealthResponse(status="UP")

    @application.get("/ready", tags=["health"])
    async def readiness_check(request: Request) -> JSONResponse:
        """Readiness endpoint verifying configured database, Redis, and storage dependencies."""
        deps: dict[str, str] = {}
        try:
            deps["database"] = await check_database_health(request.app.state.db_engine)
        except Exception as exc:
            logger.warning("Database readiness check failed: %s", type(exc).__name__)
            deps["database"] = "DOWN"

        try:
            deps["redis"] = await check_redis_health(app_settings)
        except Exception as exc:
            logger.warning("Redis readiness check failed: %s", type(exc).__name__)
            deps["redis"] = "DOWN"

        try:
            deps["object_storage"] = await check_storage_health(app_settings)
        except Exception as exc:
            logger.warning("Object storage readiness check failed: %s", type(exc).__name__)
            deps["object_storage"] = "DOWN"

        all_up = all(state in {"UP", "NOT_CONFIGURED"} for state in deps.values())
        any_down = any(state == "DOWN" for state in deps.values())
        overall = "READY" if (all_up and not any_down) else "NOT_READY"
        http_status = (
            status.HTTP_200_OK
            if overall == "READY"
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )
        return JSONResponse(
            status_code=http_status,
            content={"status": overall, "dependencies": deps},
        )

    return application


app = create_app()


if __name__ == "__main__":
    current_settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=current_settings.app_host,
        port=current_settings.app_port,
        reload=current_settings.is_development,
    )

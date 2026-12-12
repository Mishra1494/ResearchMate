import uuid
from collections.abc import Awaitable, Callable

import uvicorn
from fastapi import FastAPI, Request, Response

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx
from app.schemas.common import RootHealthResponse

REQUEST_ID_HEADER = "X-Request-ID"
MAX_REQUEST_ID_LENGTH = 128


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

    application = FastAPI(
        title="ResearchMate AI Service",
        version=app_settings.app_version,
        description="Internal AI and RAG processing service for ResearchMate.",
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
    )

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

    @application.get("/health", response_model=RootHealthResponse, tags=["health"])
    async def root_health() -> RootHealthResponse:
        """Lightweight liveness endpoint suitable for container health checks."""
        return RootHealthResponse(status="UP")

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

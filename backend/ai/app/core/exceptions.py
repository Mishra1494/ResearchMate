import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.common import ApiErrorDetail, ApiErrorResponse

logger = logging.getLogger(__name__)


class AIServiceException(Exception):
    """Base application exception aligned with ResearchMate error contracts."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: dict[str, Any] | None = None,
        retryable: bool = False,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        self.retryable = retryable
        super().__init__(message)


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    retryable: bool = False,
) -> JSONResponse:
    request_id = getattr(request.state, "request_id", None)
    payload = ApiErrorResponse(
        success=False,
        data=None,
        error=ApiErrorDetail(
            code=code,
            message=message,
            details=details or {},
            retryable=retryable,
        ),
        request_id=request_id,
        timestamp=datetime.now(UTC).isoformat(),
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump())


def _http_status_to_code(status_code: int) -> str:
    mapping = {
        status.HTTP_400_BAD_REQUEST: "INVALID_REQUEST",
        status.HTTP_401_UNAUTHORIZED: "UNAUTHORIZED_SERVICE",
        status.HTTP_403_FORBIDDEN: "ACCESS_DENIED",
        status.HTTP_404_NOT_FOUND: "RESOURCE_NOT_FOUND",
        status.HTTP_409_CONFLICT: "RESOURCE_CONFLICT",
        status.HTTP_422_UNPROCESSABLE_CONTENT: "VALIDATION_FAILED",
        status.HTTP_429_TOO_MANY_REQUESTS: "RATE_LIMIT_EXCEEDED",
        status.HTTP_503_SERVICE_UNAVAILABLE: "AI_SERVICE_UNAVAILABLE",
    }
    return mapping.get(status_code, "INTERNAL_AI_ERROR")


def register_exception_handlers(app: FastAPI) -> None:
    """Register standardized exception handlers on the FastAPI application."""

    @app.exception_handler(AIServiceException)
    async def ai_service_exception_handler(
        request: Request,
        exc: AIServiceException,
    ) -> JSONResponse:
        return _error_response(
            request=request,
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
            retryable=exc.retryable,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        fields = [
            {
                "field": ".".join(str(part) for part in err.get("loc", ())),
                "code": err.get("type", "VALIDATION_ERROR"),
                "message": err.get("msg", "Invalid value."),
            }
            for err in exc.errors()
        ]
        return _error_response(
            request=request,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            code="VALIDATION_FAILED",
            message="Please correct the invalid fields.",
            details={"fields": fields},
            retryable=False,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        code = _http_status_to_code(exc.status_code)
        message = str(exc.detail) if exc.detail else "Request failed."
        return _error_response(
            request=request,
            status_code=exc.status_code,
            code=code,
            message=message,
            retryable=exc.status_code >= 500,
        )

    @app.exception_handler(Exception)
    async def unexpected_exception_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        logger.exception("Unhandled exception for request %s", request_id, exc_info=exc)
        return _error_response(
            request=request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_AI_ERROR",
            message="An unexpected error occurred.",
            retryable=False,
        )

from typing import Any

from pydantic import BaseModel, Field


class ApiErrorDetail(BaseModel):
    """Structured error payload aligned with the ResearchMate error contract."""

    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    retryable: bool = False


class ApiErrorResponse(BaseModel):
    """Standardized API error response envelope."""

    success: bool = False
    data: None = None
    error: ApiErrorDetail
    request_id: str | None = None
    timestamp: str


class ApiResponse[T](BaseModel):
    """Standardized API success response envelope."""

    success: bool = True
    data: T | None = None
    error: ApiErrorDetail | None = None
    request_id: str | None = None


class HealthResponse(BaseModel):
    """Response model for the versioned AI service health check."""

    success: bool = True
    service: str
    status: str = "UP"


class RootHealthResponse(BaseModel):
    """Lightweight root health response suitable for container health probes."""

    status: str = "UP"

import hmac

from fastapi import Header, Request, status

from app.core.config import Settings
from app.core.exceptions import AIServiceException


async def require_internal_service_auth(
    request: Request,
    authorization: str | None = Header(default=None),
) -> None:
    """Validate internal service-to-service bearer authentication (fail closed)."""
    settings: Settings = request.app.state.settings
    expected_token = settings.ai_service_token
    if not expected_token:
        raise AIServiceException(
            code="UNAUTHORIZED_SERVICE",
            message="Internal service authentication is not configured.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            retryable=False,
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise AIServiceException(
            code="UNAUTHORIZED_SERVICE",
            message="Missing or invalid internal service authorization header.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            retryable=False,
        )

    supplied_token = authorization.removeprefix("Bearer ").strip()
    if not supplied_token or not hmac.compare_digest(supplied_token, expected_token):
        raise AIServiceException(
            code="UNAUTHORIZED_SERVICE",
            message="Invalid internal service credentials.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            retryable=False,
        )

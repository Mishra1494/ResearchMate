import asyncio
import random
from collections.abc import Awaitable, Callable

import httpx
from fastapi import status

from app.core.exceptions import AIServiceException

RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})


async def execute_with_retry(
    operation: Callable[[], Awaitable[httpx.Response]],
    *,
    max_retries: int,
    unavailable_code: str,
    unavailable_message: str,
    rate_limit_code: str | None = None,
    base_delay_seconds: float = 0.25,
) -> httpx.Response:
    """Execute an async HTTP provider request with bounded exponential backoff and jitter.

    Never retries permanent client errors (400, 401, 403, 404, 422).
    """
    attempt = 0
    while True:
        try:
            response = await operation()
        except httpx.TimeoutException as exc:
            if attempt >= max_retries:
                raise AIServiceException(
                    code="PROCESSING_TIMEOUT",
                    message=unavailable_message,
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    retryable=True,
                ) from exc
        except httpx.RequestError as exc:
            if attempt >= max_retries:
                raise AIServiceException(
                    code=unavailable_code,
                    message=unavailable_message,
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    retryable=True,
                ) from exc
        else:
            if response.status_code < 400:
                return response

            if response.status_code not in RETRYABLE_STATUS_CODES or attempt >= max_retries:
                if response.status_code == 429:
                    raise AIServiceException(
                        code=rate_limit_code or unavailable_code,
                        message="Upstream AI provider rate limit exceeded.",
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        retryable=True,
                    )
                if response.status_code in {400, 413, 422}:
                    raise AIServiceException(
                        code="INVALID_MODEL_RESPONSE"
                        if response.status_code == 422
                        else unavailable_code,
                        message=unavailable_message,
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        retryable=False,
                    )
                raise AIServiceException(
                    code=unavailable_code,
                    message=unavailable_message,
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    retryable=response.status_code in RETRYABLE_STATUS_CODES,
                )

        delay = base_delay_seconds * (2**attempt) + random.uniform(0.0, 0.15)
        attempt += 1
        await asyncio.sleep(delay)

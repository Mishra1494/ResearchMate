from typing import Any

import httpx
import redis.asyncio as aioredis

from app.core.config import Settings


class UpstashRestClient:
    """Async Upstash Redis REST API client for lightweight key/value operations."""

    def __init__(self, rest_url: str, rest_token: str, timeout: float = 5.0) -> None:
        self._rest_url = rest_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {rest_token}"}
        self._timeout = timeout

    async def execute(self, *command: str | int) -> Any:
        """Execute a Redis command over the Upstash REST API."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                self._rest_url,
                headers=self._headers,
                json=list(command),
            )
            response.raise_for_status()
            payload = response.json()
            return payload.get("result")

    async def ping(self) -> bool:
        return (await self.execute("PING")) == "PONG"

    async def set(self, key: str, value: str, ex: int | None = None) -> bool:
        args: list[str | int] = ["SET", key, value]
        if ex is not None:
            args.extend(["EX", ex])
        return (await self.execute(*args)) == "OK"

    async def get(self, key: str) -> str | None:
        result = await self.execute("GET", key)
        return str(result) if result is not None else None

    async def delete(self, *keys: str) -> int:
        result = await self.execute("DEL", *keys)
        return int(result or 0)


def create_redis_tcp_client(settings: Settings) -> aioredis.Redis | None:
    """Create an async Redis TLS TCP client from REDIS_URL when configured."""
    if not settings.redis_url:
        return None
    return aioredis.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )


async def check_redis_health(settings: Settings) -> str:
    """Verify Redis connectivity via TLS TCP (or REST fallback)."""
    if settings.is_redis_tcp_configured:
        client = create_redis_tcp_client(settings)
        if client is not None:
            try:
                ok = await client.ping()
                return "UP" if ok else "DOWN"
            finally:
                await client.aclose()

    if settings.is_redis_rest_configured and settings.upstash_redis_rest_url:
        rest_client = UpstashRestClient(
            rest_url=settings.upstash_redis_rest_url,
            rest_token=settings.upstash_redis_rest_token or "",
        )
        return "UP" if await rest_client.ping() else "DOWN"

    return "NOT_CONFIGURED"

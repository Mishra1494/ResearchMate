from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx

from app.core.config import Settings


@dataclass(frozen=True)
class BucketInfo:
    """Minimal metadata describing an object storage bucket."""

    name: str
    is_public: bool


class StorageProvider(ABC):
    """Provider-independent object storage abstraction."""

    @abstractmethod
    async def check_bucket(self) -> BucketInfo:
        """Verify the configured bucket exists and inspect its visibility."""

    @abstractmethod
    async def upload_bytes(
        self,
        object_key: str,
        content: bytes,
        content_type: str = "application/pdf",
        upsert: bool = False,
    ) -> str:
        """Upload raw bytes to object_key and return the stored key."""

    @abstractmethod
    async def download_bytes(self, object_key: str) -> bytes:
        """Download object bytes from object_key."""

    @abstractmethod
    async def delete_objects(self, object_keys: list[str]) -> None:
        """Delete one or more objects by key."""

    @abstractmethod
    async def create_signed_download_url(
        self,
        object_key: str,
        expires_in_seconds: int = 300,
    ) -> str:
        """Create a short-lived signed URL for reading an object."""

    @abstractmethod
    async def create_signed_upload_url(self, object_key: str) -> str:
        """Create a short-lived signed URL for uploading an object."""


class SupabaseStorageProvider(StorageProvider):
    """Supabase Storage implementation using trusted backend secret credentials."""

    def __init__(
        self,
        supabase_url: str,
        bucket: str,
        secret_key: str,
        timeout: float = 15.0,
    ) -> None:
        self._base_url = supabase_url.rstrip("/")
        self._bucket = bucket
        self._headers = {
            "apikey": secret_key,
            "Authorization": f"Bearer {secret_key}",
        }
        self._timeout = timeout

    def _normalize_storage_url(self, relative_or_full: str) -> str:
        if relative_or_full.startswith("http"):
            return relative_or_full
        path = relative_or_full if relative_or_full.startswith("/") else f"/{relative_or_full}"
        if path.startswith("/storage/v1"):
            return f"{self._base_url}{path}"
        return f"{self._base_url}/storage/v1{path}"

    async def check_bucket(self) -> BucketInfo:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(
                f"{self._base_url}/storage/v1/bucket/{self._bucket}",
                headers=self._headers,
            )
            response.raise_for_status()
            payload = response.json()
            return BucketInfo(
                name=str(payload.get("name", self._bucket)),
                is_public=bool(payload.get("public", False)),
            )

    async def upload_bytes(
        self,
        object_key: str,
        content: bytes,
        content_type: str = "application/pdf",
        upsert: bool = False,
    ) -> str:
        headers = {
            **self._headers,
            "Content-Type": content_type,
            "x-upsert": "true" if upsert else "false",
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                f"{self._base_url}/storage/v1/object/{self._bucket}/{object_key.lstrip('/')}",
                headers=headers,
                content=content,
            )
            response.raise_for_status()
            return object_key

    async def download_bytes(self, object_key: str) -> bytes:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(
                f"{self._base_url}/storage/v1/object/authenticated/{self._bucket}/{object_key.lstrip('/')}",
                headers=self._headers,
            )
            response.raise_for_status()
            return response.content

    async def delete_objects(self, object_keys: list[str]) -> None:
        if not object_keys:
            return
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.request(
                "DELETE",
                f"{self._base_url}/storage/v1/object/{self._bucket}",
                headers={**self._headers, "Content-Type": "application/json"},
                json={"prefixes": [key.lstrip("/") for key in object_keys]},
            )
            response.raise_for_status()

    async def create_signed_download_url(
        self,
        object_key: str,
        expires_in_seconds: int = 300,
    ) -> str:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                f"{self._base_url}/storage/v1/object/sign/{self._bucket}/{object_key.lstrip('/')}",
                headers={**self._headers, "Content-Type": "application/json"},
                json={"expiresIn": expires_in_seconds},
            )
            response.raise_for_status()
            payload = response.json()
            return self._normalize_storage_url(str(payload["signedURL"]))

    async def create_signed_upload_url(self, object_key: str) -> str:
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(
                f"{self._base_url}/storage/v1/object/upload/sign/{self._bucket}/{object_key.lstrip('/')}",
                headers={**self._headers, "Content-Type": "application/json"},
                json={},
            )
            response.raise_for_status()
            payload = response.json()
            signed_path = payload.get("url") or payload.get("signedURL")
            return self._normalize_storage_url(str(signed_path))


def create_storage_provider(settings: Settings) -> StorageProvider | None:
    """Instantiate the configured StorageProvider when credentials are present."""
    if not settings.is_storage_configured:
        return None
    return SupabaseStorageProvider(
        supabase_url=settings.supabase_url or "",
        bucket=settings.supabase_storage_bucket,
        secret_key=settings.supabase_secret_key or "",
    )


async def check_storage_health(settings: Settings) -> str:
    """Verify configured object storage bucket accessibility without modifying objects."""
    provider = create_storage_provider(settings)
    if provider is None:
        return "NOT_CONFIGURED"
    info = await provider.check_bucket()
    return "UP" if info.name == settings.supabase_storage_bucket else "DOWN"

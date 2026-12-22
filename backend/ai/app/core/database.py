import ssl
from collections.abc import AsyncIterator

from fastapi import Request, status
from sqlalchemy import MetaData, text
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import Settings
from app.core.exceptions import AIServiceException

AI_SCHEMA = "ai_schema"
EXTENSIONS_SCHEMA = "extensions"

NAMING_CONVENTION: dict[str, str] = {
    "ix": "idx_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "chk_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base for all AI service SQLAlchemy models scoped to ai_schema."""

    metadata = MetaData(schema=AI_SCHEMA, naming_convention=NAMING_CONVENTION)


def _build_ssl_argument(settings: Settings) -> ssl.SSLContext | bool:
    mode = settings.ai_db_ssl_mode.strip().lower()
    if mode == "disable":
        return False

    if mode in {"verify-ca", "verify-full"}:
        ctx = ssl.create_default_context(cafile=settings.ai_db_ssl_root_cert)
        ctx.check_hostname = mode == "verify-full"
        ctx.verify_mode = ssl.CERT_REQUIRED
        return ctx

    # PostgreSQL "require" encrypts TLS transport without requiring a local CA bundle.
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def build_async_engine(
    settings: Settings,
    *,
    use_migration_credentials: bool = False,
) -> AsyncEngine | None:
    """Create the async SQLAlchemy engine for Supabase PostgreSQL."""
    if use_migration_credentials:
        if not settings.is_migration_database_configured:
            return None
        username = settings.ai_migration_db_user
        password = settings.ai_migration_db_password
    else:
        if not settings.is_database_configured:
            return None
        username = settings.ai_db_user
        password = settings.ai_db_password

    url = URL.create(
        drivername="postgresql+asyncpg",
        username=username,
        password=password,
        host=settings.ai_db_host,
        port=settings.ai_db_port,
        database=settings.ai_db_name,
    )

    engine_kwargs: dict[str, object] = {
        "connect_args": {
            "ssl": _build_ssl_argument(settings),
            "timeout": 10,
            "server_settings": {"search_path": f"{AI_SCHEMA}, {EXTENSIONS_SCHEMA}"},
        },
    }
    if use_migration_credentials:
        engine_kwargs["poolclass"] = NullPool
    else:
        engine_kwargs.update(
            {
                "pool_pre_ping": True,
                "pool_size": 5,
                "max_overflow": 5,
                "pool_recycle": 300,
            }
        )

    return create_async_engine(url, **engine_kwargs)


def build_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create an async session factory bound to the given engine."""
    return async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def get_db_session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """Yield an async database session with rollback protection on unhandled failures."""
    async with session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def get_db(request: Request) -> AsyncIterator[AsyncSession]:
    """FastAPI dependency yielding an async SQLAlchemy session from app state."""
    session_factory: async_sessionmaker[AsyncSession] | None = getattr(
        request.app.state, "db_session_factory", None
    )
    if session_factory is None:
        raise AIServiceException(
            code="DATABASE_UNAVAILABLE",
            message="AI database connection is not configured.",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    async for session in get_db_session(session_factory):
        yield session


async def check_database_health(engine: AsyncEngine | None) -> str:
    """Execute a lightweight SELECT 1 probe against PostgreSQL."""
    if engine is None:
        return "NOT_CONFIGURED"
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        return "UP" if result.scalar() == 1 else "DOWN"

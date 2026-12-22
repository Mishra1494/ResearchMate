import asyncio
from logging.config import fileConfig

from sqlalchemy.engine import Connection

import app.database.models  # noqa: F401
from alembic import context
from app.core.config import get_settings
from app.core.database import AI_SCHEMA, Base, build_async_engine

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def include_name(name: str | None, type_: str, parent_names: dict[str, str | None]) -> bool:
    """Restrict Alembic inspection strictly to ai_schema."""
    if type_ == "schema":
        return name == AI_SCHEMA
    if type_ == "table" and name == "alembic_version":
        return False
    return True


def do_run_migrations(connection: Connection) -> None:
    """Execute migrations synchronously within the async SQLAlchemy connection."""
    # Ensure SQLAlchemy reflects ai_schema with its explicit schema name even though
    # PostgreSQL search_path puts ai_schema first for extension/object resolution.
    connection.dialect.default_schema_name = "public"
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        version_table="alembic_version",
        version_table_schema=AI_SCHEMA,
        include_schemas=True,
        include_name=include_name,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Build an async migration engine using AI migration credentials and run migrations."""
    settings = get_settings()
    engine = build_async_engine(settings, use_migration_credentials=True)
    if engine is None:
        raise RuntimeError(
            "Alembic migration credentials are not configured. "
            "Set AI_DB_HOST, AI_MIGRATION_DB_USER, and AI_MIGRATION_DB_PASSWORD."
        )

    try:
        async with engine.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await engine.dispose()


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode without an active database connection."""
    context.configure(
        url="postgresql+asyncpg://",
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table="alembic_version",
        version_table_schema=AI_SCHEMA,
        include_schemas=True,
        include_name=include_name,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode using the async SQLAlchemy engine."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

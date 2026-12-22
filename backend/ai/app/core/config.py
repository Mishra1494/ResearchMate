from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT_ENV = Path(__file__).resolve().parents[4] / ".env"
_SERVICE_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables and optional .env files."""

    model_config = SettingsConfigDict(
        env_file=(str(_REPO_ROOT_ENV), str(_SERVICE_ENV)),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="researchmate-ai")
    app_version: str = Field(default="0.1.0")
    app_env: Literal["development", "staging", "production"] = Field(default="development")
    app_host: str = Field(default="127.0.0.1")
    app_port: int = Field(default=8001, ge=1, le=65535)
    log_level: str = Field(default="INFO")

    # Python AI Runtime PostgreSQL (least-privilege DML on ai_schema)
    ai_db_host: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AI_DB_HOST", "SUPABASE_DB_HOST"),
    )
    ai_db_port: int = Field(
        default=5432,
        ge=1,
        le=65535,
        validation_alias=AliasChoices("AI_DB_PORT", "SUPABASE_DB_PORT"),
    )
    ai_db_name: str = Field(
        default="postgres",
        validation_alias=AliasChoices("AI_DB_NAME", "SUPABASE_DB_NAME"),
    )
    ai_db_user: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AI_DB_USER", "SUPABASE_DB_USER"),
    )
    ai_db_password: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AI_DB_PASSWORD", "SUPABASE_DB_PASSWORD"),
    )
    ai_db_ssl_mode: str = Field(
        default="require",
        validation_alias=AliasChoices("AI_DB_SSL_MODE", "SUPABASE_DB_SSL_MODE"),
    )
    ai_db_ssl_root_cert: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AI_DB_SSL_ROOT_CERT", "SUPABASE_DB_SSL_ROOT_CERT"),
    )

    # Python AI Alembic Migration Credentials (owner of ai_schema)
    ai_migration_db_user: str | None = Field(default=None)
    ai_migration_db_password: str | None = Field(default=None)

    # Embedding vector dimension (must match the selected model & pgvector HNSW column)
    embedding_dimensions: int = Field(
        default=1536,
        ge=1,
        le=2000,
        validation_alias=AliasChoices("EMBEDDING_DIMENSIONS", "AI_EMBEDDING_DIMENSIONS"),
    )

    # Internal service-to-service authentication (Core -> AI)
    ai_service_token: str | None = Field(default=None)

    # Embedding provider configuration (provider-independent)
    embedding_provider: str = Field(default="openai_compatible")
    embedding_base_url: str | None = Field(default=None)
    embedding_api_key: str | None = Field(default=None)
    embedding_model_name: str = Field(default="text-embedding-3-small")
    embedding_model_version: str | None = Field(default=None)
    embedding_timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    embedding_max_retries: int = Field(default=2, ge=0, le=5)

    # Reranker configuration (http | lexical_fallback | none)
    reranker_provider: Literal["http", "lexical_fallback", "none"] = Field(
        default="lexical_fallback"
    )
    reranker_base_url: str | None = Field(default=None)
    reranker_api_key: str | None = Field(default=None)
    reranker_model_name: str | None = Field(default=None)
    reranker_timeout_seconds: float = Field(default=15.0, gt=0.0, le=120.0)
    reranker_max_retries: int = Field(default=1, ge=0, le=5)
    reranker_fallback_on_error: bool = Field(default=True)

    # LLM generation configuration (provider-independent)
    llm_provider: str = Field(default="openai_compatible")
    llm_base_url: str | None = Field(default=None)
    llm_api_key: str | None = Field(default=None)
    llm_model_name: str = Field(default="gpt-4o-mini")
    llm_timeout_seconds: float = Field(default=60.0, gt=0.0, le=300.0)
    llm_max_retries: int = Field(default=2, ge=0, le=5)

    # RAG retrieval & context construction defaults
    rag_vector_top_k: int = Field(default=20, ge=1, le=100)
    rag_keyword_top_k: int = Field(default=20, ge=1, le=100)
    rag_rrf_k: int = Field(default=60, ge=1, le=1000)
    rag_candidate_limit: int = Field(default=15, ge=1, le=100)
    rag_rerank_top_n: int = Field(default=8, ge=1, le=50)
    rag_context_token_budget: int = Field(default=4000, ge=256, le=32000)
    rag_min_vector_similarity: float = Field(default=0.15, ge=0.0, le=1.0)
    rag_default_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    rag_default_max_tokens: int = Field(default=2000, ge=64, le=8192)
    rag_enable_query_rewriting: bool = Field(default=False)

    # Upstash Redis (REST & TLS TCP)
    upstash_redis_rest_url: str | None = Field(default=None)
    upstash_redis_rest_token: str | None = Field(default=None)
    redis_url: str | None = Field(default=None)

    # Supabase Storage (trusted backend access only)
    supabase_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_URL"),
    )
    supabase_storage_bucket: str = Field(default="researchmate-papers")
    supabase_secret_key: str | None = Field(default=None)

    @property
    def is_development(self) -> bool:
        """Return True when running in the local development environment."""
        return self.app_env == "development"

    @property
    def is_database_configured(self) -> bool:
        """Return True when required runtime PostgreSQL connection settings are present."""
        return bool(self.ai_db_host and self.ai_db_user and self.ai_db_password)

    @property
    def is_migration_database_configured(self) -> bool:
        """Return True when dedicated Alembic migration credentials are present."""
        return bool(
            self.ai_db_host and self.ai_migration_db_user and self.ai_migration_db_password
        )

    @property
    def is_redis_tcp_configured(self) -> bool:
        """Return True when Redis TCP URL is configured."""
        return bool(self.redis_url)

    @property
    def is_redis_rest_configured(self) -> bool:
        """Return True when Upstash Redis REST credentials are configured."""
        return bool(self.upstash_redis_rest_url and self.upstash_redis_rest_token)

    @property
    def is_storage_configured(self) -> bool:
        """Return True when Supabase Storage backend credentials are configured."""
        return bool(
            self.supabase_url and self.supabase_storage_bucket and self.supabase_secret_key
        )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()

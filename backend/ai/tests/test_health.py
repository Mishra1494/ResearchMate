from pathlib import Path

from alembic.config import Config
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.database import AI_SCHEMA, Base
from app.main import app, create_app

client = TestClient(app)


def test_app_imports_and_metadata() -> None:
    assert app.title == "ResearchMate AI Service"
    assert app.version == "0.1.0"


def test_v1_health_returns_up() -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert response.json() == {
        "success": True,
        "service": "researchmate-ai",
        "status": "UP",
    }


def test_root_health_returns_up() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "UP"}


def test_ready_without_external_services_configured() -> None:
    isolated_settings = Settings(
        _env_file=None,
        supabase_db_host=None,
        supabase_db_user=None,
        supabase_db_password=None,
        redis_url=None,
        upstash_redis_rest_url=None,
        upstash_redis_rest_token=None,
        supabase_url=None,
        supabase_secret_key=None,
    )
    isolated_app = create_app(settings=isolated_settings)
    with TestClient(isolated_app) as isolated_client:
        response = isolated_client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "READY",
        "dependencies": {
            "database": "NOT_CONFIGURED",
            "redis": "NOT_CONFIGURED",
            "object_storage": "NOT_CONFIGURED",
        },
    }


def test_not_found_uses_standard_error_envelope() -> None:
    response = client.get("/api/v1/does-not-exist", headers={"X-Request-ID": "req-test-001"})

    assert response.status_code == 404
    assert response.headers.get("X-Request-ID") == "req-test-001"
    body = response.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert body["request_id"] == "req-test-001"
    assert "timestamp" in body


def test_openapi_docs_available_in_development() -> None:
    docs_response = client.get("/docs")
    schema_response = client.get("/openapi.json")

    assert docs_response.status_code == 200
    assert schema_response.status_code == 200
    assert "/api/v1/health" in schema_response.json()["paths"]


def test_alembic_config_and_schema_isolation() -> None:
    import app.database.models  # noqa: F401

    alembic_ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    alembic_cfg = Config(str(alembic_ini))

    assert alembic_cfg.get_main_option("script_location")
    assert Base.metadata.schema == AI_SCHEMA
    assert len(Base.metadata.tables) == 15
    assert {table.schema for table in Base.metadata.tables.values()} == {AI_SCHEMA}

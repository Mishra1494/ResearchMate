from fastapi.testclient import TestClient

from app.main import app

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

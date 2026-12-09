from fastapi.testclient import TestClient

from src.api.common.exceptions import ExternalServiceError, InternalServiceError
from src.api.main import app
from src.services.crew_service import normalize_crew_id


def test_legacy_deprecation_headers_on_root_routes_only(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    client = TestClient(app)

    # Legacy root route gets RFC 8594 Deprecation headers
    r_legacy = client.get("/crews")
    assert r_legacy.status_code == 200
    assert r_legacy.headers.get("Deprecation") == "true"
    assert '</api/v1/crews>; rel="successor-version"' in (r_legacy.headers.get("Link") or "")

    # Versioned v1 route and /health do NOT get Deprecation header
    r_v1 = client.get("/api/v1/system/health")
    assert r_v1.status_code == 200
    assert r_v1.headers.get("Deprecation") is None

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.headers.get("Deprecation") is None


def test_standard_service_exceptions():
    err500 = InternalServiceError()
    assert err500.status_code == 500
    assert err500.code == "INTERNAL_SERVICE_ERROR"

    err502 = ExternalServiceError("openai")
    assert err502.status_code == 502
    assert err502.code == "EXTERNAL_SERVICE_ERROR"
    assert err502.details["service"] == "openai"


def test_crew_service_normalize_id():
    assert normalize_crew_id("software_crew") == "crew_default"
    assert normalize_crew_id("ops_crew") == "crew_operations"
    assert normalize_crew_id("research") == "crew_research"
    assert normalize_crew_id("custom_crew") == "custom_crew"

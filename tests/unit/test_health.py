from fastapi.testclient import TestClient

from contract_intel.api.app import app


def test_health_answers_even_without_loaded_services() -> None:
    # The module-level app outside its lifespan (as in the CI Docker check before data
    # exists): /health must still answer, reporting a degraded state instead of failing.
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in ("ok", "degraded")

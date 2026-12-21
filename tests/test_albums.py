"""El Catálogo semilla en la frontera HTTP: `GET /api/albums` y el Oyente que lo pide."""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize("headers", [{}, {"X-Listener-Id": ""}, {"X-Listener-Id": "oyente-demo"}])
def test_without_a_known_listener_the_catalog_answers_unknown_listener(api: TestClient, headers: dict) -> None:
    response = api.get("/api/albums", headers=headers)
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail.keys() == {"reason", "message", "trace_id"}
    assert detail["reason"] == "unknown_listener"
    assert "Selector de Oyente" in detail["message"]
    assert detail["trace_id"] is None

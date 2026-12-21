"""El indicador del agente: la API pregunta por el MCP y las lecturas no dependen de él."""

import socket
import time
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def stopped_mcp_url() -> str:
    """Nadie escucha ahí, como cuando se detiene el contenedor `mcp`."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{probe.getsockname()[1]}"


@pytest.fixture
def hung_mcp_url() -> Iterator[str]:
    """Acepta la conexión y nunca contesta."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        yield f"http://127.0.0.1:{server.getsockname()[1]}"


def test_the_agent_is_on_while_the_mcp_answers(
    api: TestClient, mcp_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MCP_URL", mcp_url)

    response = api.get("/api/agent-status")

    assert response.status_code == 200
    assert response.json() == {"mcp_enabled": True}


@pytest.mark.parametrize("switched_off", ["stopped_mcp_url", "disabled_mcp_url", "hung_mcp_url"])
def test_the_agent_is_off_and_the_reads_keep_working(
    api: TestClient, monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest, switched_off: str
) -> None:
    monkeypatch.setenv("MCP_URL", request.getfixturevalue(switched_off))

    started = time.monotonic()
    response = api.get("/api/agent-status")
    elapsed = time.monotonic() - started

    assert response.status_code == 200
    assert response.json() == {"mcp_enabled": False}
    assert elapsed < 2, "El chequeo espera como mucho 1 s"
    assert api.get("/api/listeners").status_code == 200

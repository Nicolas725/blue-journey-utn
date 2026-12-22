"""Una vuelta de Co-Work en la frontera HTTP: `POST /cowork/intent` hasta que la skill elegida recibe el control."""

import json
import logging
import shutil
import time
import uuid
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from llm_stub import LlmStub

pytestmark = pytest.mark.usefixtures("mcp_url")

SKILLS_DIR = Path(__file__).parent.parent / "skills"
SKILL_VERSIONS = {"recommend_albums": "1.1.0", "add_to_library": "1.0.0", "remove_from_library": "1.0.0"}
INTENT = {
    "selected_ids": ["kind-of-blue-1959"],
    "current_view": "album_detail",
    "human_intent": "hola, ¿cómo andás?",
    "constraints": {"max_recommendations": 3},
}


def ask(api: TestClient, listener_id: str = "ariel", **change: Any) -> httpx.Response:
    return api.post("/cowork/intent", headers={"X-Listener-Id": listener_id}, json=INTENT | change)


def audit(admin: psycopg.Connection) -> list[tuple]:
    return admin.execute(
        "SELECT trace_id::text, stage, listener_id, skill, detail FROM audit_log ORDER BY id"
    ).fetchall()


def stages(admin: psycopg.Connection) -> list[str]:
    return [stage for _, stage, *_ in audit(admin)]


def server_log(caplog: pytest.LogCaptureFixture) -> list[dict[str, Any]]:
    """Las etapas que quedaron en el log del servidor, una por línea."""
    return [json.loads(record.getMessage()) for record in caplog.records if record.name.startswith("app.api")]


# ---------- Router ----------


def test_an_intent_that_matches_no_skill_is_answered_and_audited(
    api: TestClient, admin: psycopg.Connection, caplog: pytest.LogCaptureFixture
) -> None:
    response = ask(api, human_intent="  hola, ¿cómo andás?  ")

    assert response.status_code == 200
    body = response.json()
    trace_id = body.pop("trace_id")
    assert uuid.UUID(trace_id).version == 4
    assert "«recomendame…»" in body.pop("message")
    assert body == {"response_type": "no_skill", "cause": "none"}
    assert audit(admin) == [
        (trace_id, "INTENT_RECEIVED", "ariel", None, INTENT),
        (trace_id, "ROUTER_NO_SKILL", "ariel", None, {"cause": "none"}),
    ]
    assert [(line["stage"], line["trace_id"]) for line in server_log(caplog)] == [
        ("INTENT_RECEIVED", trace_id),
        ("ROUTER_NO_SKILL", trace_id),
    ]


def test_an_intent_that_matches_two_skills_is_ambiguous(api: TestClient, admin: psycopg.Connection) -> None:
    response = ask(api, current_view="catalog", human_intent="recomendame y agregá a mi biblioteca")

    assert response.status_code == 200
    body = response.json()
    assert (body["response_type"], body["cause"]) == ("no_skill", "ambiguous")
    assert "No me queda claro" in body["message"]
    assert audit(admin)[1:] == [(body["trace_id"], "ROUTER_NO_SKILL", "ariel", None, {"cause": "ambiguous"})]


def test_each_request_has_its_own_trace(api: TestClient) -> None:
    assert ask(api).json()["trace_id"] != ask(api).json()["trace_id"]


@pytest.mark.parametrize(
    ("view", "human_intent", "skill"),
    [
        ("album_detail", "recomendame discos parecidos a este", "recommend_albums"),
        ("catalog", "Agregá los discos seleccionados a mi biblioteca", "add_to_library"),
        ("personal_library", "quitá los discos seleccionados de mi biblioteca", "remove_from_library"),
        ("recommendations", "SUMÁ estos", "add_to_library"),
        ("catalog", "¿me añadís este?", "add_to_library"),
        ("catalog", "¿Qué   escucho después?", "recommend_albums"),
        # La vista filtra antes: en Mi Biblioteca no se agrega, así que acá no hay ambigüedad.
        ("personal_library", "recomendame algo para agregar", "recommend_albums"),
    ],
)
def test_only_the_matching_skill_is_loaded(
    api: TestClient, admin: psycopg.Connection, view: str, human_intent: str, skill: str
) -> None:
    ask(api, current_view=view, human_intent=human_intent)

    loaded = [(listener_id, name, detail) for _, stage, listener_id, name, detail in audit(admin) if stage == "SKILL_LOADED"]
    assert loaded == [("ariel", skill, {"skill_version": SKILL_VERSIONS[skill]})]
    assert stages(admin)[:2] == ["INTENT_RECEIVED", "SKILL_LOADED"]


@pytest.mark.parametrize(
    ("view", "human_intent"),
    [("catalog", "agregá los discos"), ("personal_library", "quitá los discos")],
)
def test_a_skill_that_is_not_built_yet_says_so(
    api: TestClient, admin: psycopg.Connection, view: str, human_intent: str
) -> None:
    response = ask(api, current_view=view, human_intent=human_intent)

    # Temporal: el ticket de cada skill reemplaza este 501 por su respuesta.
    assert response.status_code == 501
    detail = response.json()["detail"]
    assert detail["reason"] == "skill_not_implemented"
    assert audit(admin)[-1][:2] == (detail["trace_id"], "SKILL_LOADED")


@pytest.mark.parametrize(
    ("view", "human_intent"),
    [
        ("catalog", "contame un resumen"),  # `sum` no es el comienzo de «resumen»
        ("catalog", "quitá este disco"),  # `remove_from_library` no está en el Catálogo
        ("personal_library", "agregá este disco"),
        ("catalog", "¿qué disco escucho?"),  # «que escucho» es una secuencia de palabras
        ("catalog", "add this album"),
    ],
)
def test_a_keyword_only_counts_at_the_start_of_a_word_and_in_its_views(
    api: TestClient, view: str, human_intent: str
) -> None:
    response = ask(api, current_view=view, human_intent=human_intent)

    assert response.status_code == 200
    assert response.json()["cause"] == "none"


@pytest.fixture
def skills_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Copia de las skills reales, para poder cambiarlas."""
    copy = tmp_path / "skills"
    shutil.copytree(SKILLS_DIR, copy)
    monkeypatch.setenv("SKILLS_DIR", str(copy))
    return copy


def test_a_disabled_skill_is_never_chosen(skills_dir: Path) -> None:
    skill_file = skills_dir / "recommend_albums" / "SKILL.md"
    skill_file.write_text(skill_file.read_text(encoding="utf-8").replace("enabled: true", "enabled: false"), "utf-8")

    with TestClient(app) as api:
        assert ask(api, human_intent="recomendame algo").json()["cause"] == "none"
        # Con las dos habilitadas sería ambiguo.
        assert ask(api, human_intent="recomendame algo para agregar").status_code == 501


def test_only_the_chosen_skill_is_read_during_the_turn(skills_dir: Path) -> None:
    with TestClient(app) as api:
        shutil.rmtree(skills_dir / "recommend_albums")
        shutil.rmtree(skills_dir / "remove_from_library")
        assert ask(api, human_intent="agregá este").status_code == 501

        shutil.rmtree(skills_dir / "add_to_library")
        assert ask(api, human_intent="hola").json()["cause"] == "none"
        assert ask(api, human_intent="recomendame y agregá").json()["cause"] == "ambiguous"


# ---------- Pedidos que no llegan al router ----------


@pytest.mark.parametrize(
    "change",
    [
        {"selected_ids": []},
        {"selected_ids": ["a", "b", "c", "d", "e", "f"]},
        {"selected_ids": ["kind-of-blue-1959", "kind-of-blue-1959"]},
        {"selected_ids": "kind-of-blue-1959"},
        {"current_view": "home"},
        {"human_intent": "   "},
        {"human_intent": "a" * 501},
        {"constraints": {"max_recommendations": 0}},
        {"constraints": {"max_recommendations": 6}},
        {"constraints": {"max_recommendations": 3, "temperature": 1}},
        {"trace_id": "6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44"},
    ],
    ids=str,
)
def test_a_request_outside_the_contract_is_rejected(
    api: TestClient, admin: psycopg.Connection, change: dict[str, Any]
) -> None:
    assert ask(api, **change).status_code == 422
    assert audit(admin) == []


@pytest.mark.parametrize("missing", INTENT)
def test_every_field_is_required(api: TestClient, missing: str) -> None:
    body = {field: value for field, value in INTENT.items() if field != missing}
    assert api.post("/cowork/intent", headers={"X-Listener-Id": "ariel"}, json=body).status_code == 422


def test_the_limits_of_the_contract_are_accepted(api: TestClient) -> None:
    five = ["kind-of-blue-1959", "folk-singer-1964", "giant-steps-1960", "blue-train-1957", "idle-moments-1963"]
    assert ask(api, selected_ids=five, human_intent=f" {'a' * 500} ", constraints={}).status_code == 200


def test_an_unknown_album_stops_the_turn_before_the_router(api: TestClient, admin: psycopg.Connection) -> None:
    response = ask(api, selected_ids=["kind-of-blue-1959", "thriller-1982"], human_intent="recomendame algo")

    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail["reason"] == "unknown_album"
    assert [(trace_id, stage) for trace_id, stage, *_ in audit(admin)] == [(detail["trace_id"], "INTENT_RECEIVED")]


def test_an_unknown_listener_cannot_ask(api: TestClient, admin: psycopg.Connection) -> None:
    response = ask(api, listener_id="oyente-demo")

    assert response.status_code == 400
    assert response.json()["detail"]["reason"] == "unknown_listener"
    assert audit(admin) == []


# ---------- MCP apagado ----------


def assert_mcp_disabled(response: httpx.Response, caplog: pytest.LogCaptureFixture) -> None:
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["reason"] == "mcp_disabled"
    assert "El agente/MCP está desactivado" in detail["message"]
    assert uuid.UUID(detail["trace_id"]).version == 4
    last = server_log(caplog)[-1]
    assert (last["stage"], last["trace_id"]) == ("MCP_DISABLED", detail["trace_id"])


@pytest.mark.parametrize("switched_off", ["stopped_mcp_url", "disabled_mcp_url", "hung_mcp_url"])
def test_with_the_mcp_off_nothing_else_is_checked(
    api: TestClient,
    admin: psycopg.Connection,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
    switched_off: str,
) -> None:
    monkeypatch.setenv("MCP_URL", request.getfixturevalue(switched_off))

    # Ni el Oyente ni el álbum existen: si se hubiera consultado la base, sería un 400 o un 404.
    response = ask(api, listener_id="oyente-demo", selected_ids=["thriller-1982"])

    assert_mcp_disabled(response, caplog)
    assert len(server_log(caplog)) == 1
    assert audit(admin) == []


class FailingMcp(ThreadingHTTPServer):
    """El MCP real detrás de un intermediario que lo hace fallar después de `calls_left` llamadas a Tools o lecturas de Resources."""

    calls_left = 0
    failure = "drops"
    failed = False

    def __init__(self, upstream: str, disabled: str) -> None:
        super().__init__(("127.0.0.1", 0), FailingMcpHandler)
        self.upstream = upstream
        self.disabled = disabled


class FailingMcpHandler(BaseHTTPRequestHandler):
    server: FailingMcp

    def do_GET(self) -> None:
        self.forward()

    def do_POST(self) -> None:
        self.forward()

    def forward(self) -> None:
        server = self.server
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if b'"tools/call"' in body or b'"resources/read"' in body:
            server.failed = server.failed or server.calls_left == 0
            server.calls_left -= 1
        if server.failed and server.failure == "drops":
            self.close_connection = True
            return
        if server.failed and server.failure == "hangs":
            time.sleep(3)
            self.close_connection = True
            return
        upstream = server.disabled if server.failed else server.upstream
        headers = {name: value for name, value in self.headers.items() if name.lower() != "host"}
        answer = httpx.request(self.command, f"{upstream}{self.path}", content=body, headers=headers)
        self.send_response(answer.status_code)
        self.send_header("Content-Type", answer.headers.get("Content-Type", "application/json"))
        self.send_header("Content-Length", str(len(answer.content)))
        self.end_headers()
        self.wfile.write(answer.content)

    def log_message(self, *_: Any) -> None:
        pass


@pytest.fixture
def failing_mcp(mcp_url: str, disabled_mcp_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[FailingMcp]:
    with FailingMcp(mcp_url, disabled_mcp_url) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        monkeypatch.setenv("MCP_URL", f"http://127.0.0.1:{server.server_port}")
        yield server
        server.shutdown()


@pytest.mark.parametrize("failure", ["drops", "hangs", "switches off"])
@pytest.mark.parametrize(
    ("calls_left", "human_intent", "recorded"),
    [
        (0, "recomendame algo", []),
        (1, "recomendame algo", ["INTENT_RECEIVED"]),
        (1, "hola", ["INTENT_RECEIVED"]),
        # 5 = INTENT_RECEIVED, SKILL_LOADED y las 3 lecturas del grafo: falla al registrar la respuesta ya armada.
        (2, "recomendame algo", ["INTENT_RECEIVED", "SKILL_LOADED"]),
        (5, "recomendame algo", ["INTENT_RECEIVED", "SKILL_LOADED"]),
    ],
    ids=[
        "at the start",
        "when loading the skill",
        "when the router found none",
        "when reading the resources",
        "after the model answered",
    ],
)
def test_the_mcp_can_fail_at_any_point_of_the_turn(
    api: TestClient,
    admin: psycopg.Connection,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
    failing_mcp: FailingMcp,
    llm: LlmStub,
    failure: str,
    calls_left: int,
    human_intent: str,
    recorded: list[str],
) -> None:
    monkeypatch.setattr("app.api.mcp.CALL_TIMEOUT_SECONDS", 1)
    failing_mcp.failure = failure
    failing_mcp.calls_left = calls_left
    llm.answers({"abstention": None, "recommendations": []})

    response = ask(api, human_intent=human_intent)

    assert_mcp_disabled(response, caplog)
    assert stages(admin) == recorded
    assert len({line["trace_id"] for line in server_log(caplog)}) == 1

"""Agregar a la Biblioteca personal en la frontera HTTP: el agente prepara la Propuesta y el Oyente la resuelve."""

import asyncio
import json
import re
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Event
from typing import Any

import httpx
import jsonpatch
import psycopg
import pytest
from fastapi.testclient import TestClient
from fastmcp import Client
from fastmcp.client.client import CallToolResult
from psycopg.types.json import Jsonb

from app.api.main import app
from failing_mcp import FailingMcp
from llm_stub import LlmStub

pytestmark = pytest.mark.usefixtures("mcp_url")

SKILLS_DIR = Path(__file__).parent.parent / "skills"
INTENT = {
    "selected_ids": ["a-love-supreme-1965"],
    "current_view": "catalog",
    "human_intent": "agregá los discos seleccionados a mi biblioteca",
    "constraints": {"max_recommendations": 3},
}
SUMMARY = "Agregar A Love Supreme a tu Biblioteca personal."


def ask(api: TestClient, listener_id: str = "ariel", **change: Any) -> httpx.Response:
    return api.post("/cowork/intent", headers={"X-Listener-Id": listener_id}, json=INTENT | change)


def adds(*album_ids: str, summary: str = SUMMARY) -> dict[str, Any]:
    """Una salida `AddToLibraryOutput` del modelo."""
    return {"abstention": None, "album_ids": list(album_ids), "human_summary": summary}


def library_rows(admin: psycopg.Connection) -> list[tuple]:
    return admin.execute("SELECT * FROM personal_library ORDER BY listener_id, album_id").fetchall()


def audit_after_skill(admin: psycopg.Connection) -> list[tuple]:
    rows = admin.execute(
        "SELECT trace_id::text, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail"
        " FROM audit_log ORDER BY id"
    ).fetchall()
    assert [row[1] for row in rows[:2]] == ["INTENT_RECEIVED", "SKILL_LOADED"]
    return rows[2:]


# ---------- La Propuesta ----------


def test_the_agent_prepares_a_proposal_and_changes_nothing(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = library_rows(admin)
    llm.answers(adds("a-love-supreme-1965"))

    response = ask(api)

    assert response.status_code == 200
    body = response.json()
    trace_id, proposal_id = body["trace_id"], body["proposal"]["proposal_id"]
    assert uuid.UUID(trace_id).version == 4
    assert re.fullmatch(r"HITL-[0-9A-F]{8}", proposal_id)
    json_patch = [
        {
            "op": "add",
            "path": "/library/a-love-supreme-1965",
            "value": {
                "title": "A Love Supreme",
                "artist": "John Coltrane",
                "added_at": None,
                "proposal_id": proposal_id,
            },
        }
    ]
    assert body == {
        "response_type": "proposal",
        "trace_id": trace_id,
        "skill": "add_to_library",
        "ui_component": "HITL_DIFF_CARD",
        "proposal": {
            "proposal_id": proposal_id,
            "status": "AWAITING_HUMAN_APPROVAL",
            "human_summary": SUMMARY,
            "diffs": [
                {
                    "id": "a-love-supreme-1965",
                    "field": "in_personal_library",
                    "current_value": False,
                    "proposed_value": True,
                    "album": {"title": "A Love Supreme", "artist": "John Coltrane"},
                }
            ],
            "json_patch": json_patch,
        },
    }

    assert library_rows(admin) == before
    assert admin.execute(
        "SELECT id, listener_id, operation_type, status, proposed_payload, current_value, proposed_value, json_patch,"
        " human_summary, resolved_at, reviewed_by, trace_id::text, skill, skill_version, selected_ids FROM proposals"
    ).fetchall() == [
        (
            proposal_id,
            "ariel",
            "add_to_library",
            "AWAITING_HUMAN_APPROVAL",
            ["a-love-supreme-1965"],
            ["folk-singer-1964", "kind-of-blue-1959"],
            ["folk-singer-1964", "kind-of-blue-1959", "a-love-supreme-1965"],
            json_patch,
            SUMMARY,
            None,
            None,
            trace_id,
            "add_to_library",
            "1.0.0",
            ["a-love-supreme-1965"],
        )
    ]
    assert audit_after_skill(admin) == [
        (
            trace_id,
            "HITL_PROPOSAL_CREATED",
            "ariel",
            "add_to_library",
            "propose_add_to_library",
            proposal_id,
            None,
            {"selected_ids": ["a-love-supreme-1965"], "json_patch": json_patch, "skill_version": "1.0.0"},
        )
    ]


def test_several_albums_go_in_a_single_proposal(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    selected_ids = ["moanin-1958", "kind-of-blue-1959", "blue-train-1957"]
    llm.answers(adds("moanin-1958", "blue-train-1957"))

    proposal = ask(api, selected_ids=selected_ids).json()["proposal"]

    # Kind of Blue está seleccionado, pero ya lo tenía: no aparece.
    assert [(diff["id"], diff["current_value"], diff["proposed_value"]) for diff in proposal["diffs"]] == [
        ("moanin-1958", False, True),
        ("blue-train-1957", False, True),
    ]
    assert [(operation["op"], operation["path"]) for operation in proposal["json_patch"]] == [
        ("add", "/library/blue-train-1957"),
        ("add", "/library/moanin-1958"),
    ]
    assert admin.execute("SELECT selected_ids FROM proposals").fetchall() == [(selected_ids,)]


def test_the_patch_applies_to_the_library_the_webapp_has(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    admin.execute("DELETE FROM personal_library WHERE listener_id = 'ariel'")
    before = api.get("/api/library", headers={"X-Listener-Id": "ariel"}).json()
    llm.answers(adds("a-love-supreme-1965"))

    after = jsonpatch.apply_patch(before, ask(api).json()["proposal"]["json_patch"])

    assert before == {"library": {}}
    assert list(after["library"]) == ["a-love-supreme-1965"]


def test_the_model_receives_the_selection_and_the_library(api: TestClient, llm: LlmStub) -> None:
    llm.answers(adds("a-love-supreme-1965"))

    ask(api, selected_ids=["a-love-supreme-1965", "kind-of-blue-1959"], human_intent="agregá solo el de Coltrane")

    [request] = llm.requests
    assert request["temperature"] == 0
    assert request["response_format"]["json_schema"]["name"] == "AddToLibraryOutput"
    system, user = request["messages"]
    assert system["content"].startswith("# Add to library")
    context = json.loads(user["content"])
    assert context.keys() == {"selected_albums", "library", "human_intent"}
    assert [album["title"] for album in context["selected_albums"]] == ["A Love Supreme", "Kind of Blue"]
    assert context["library"].keys() == {"kind-of-blue-1959", "folk-singer-1964"}
    assert context["human_intent"] == "agregá solo el de Coltrane"


# ---------- Cuando no hay Propuesta ----------


def assert_there_is_no_proposal(admin: psycopg.Connection) -> None:
    assert admin.execute("SELECT id FROM proposals").fetchall() == []
    assert "HITL_PROPOSAL_CREATED" not in [row[1] for row in audit_after_skill(admin)]


def test_with_everything_already_in_the_library_it_abstains_without_calling_the_model(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    body = ask(api, selected_ids=["kind-of-blue-1959", "folk-singer-1964"]).json()

    assert body == {
        "response_type": "abstention",
        "trace_id": body["trace_id"],
        "skill": "add_to_library",
        "reason": "already_in_library",
        "message": "Los discos que seleccionaste ya están en tu Biblioteca personal.",
    }
    assert llm.requests == []
    [event] = audit_after_skill(admin)
    assert (event[1], event[3], event[7]) == ("ABSTENTION", "add_to_library", {"reason": "already_in_library"})
    assert_there_is_no_proposal(admin)


def test_when_the_model_abstains_there_is_no_proposal(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    reason = "No me queda claro cuáles querés agregar."
    llm.answers({"abstention": {"reason": reason}, "album_ids": [], "human_summary": ""})

    body = ask(api).json()

    assert (body["reason"], body["message"]) == ("llm_abstained", reason)
    assert_there_is_no_proposal(admin)


@pytest.mark.parametrize(
    ("output", "error"),
    [
        pytest.param(adds("blue-train-1957"), "blue-train-1957", id="an album that was not selected"),
        pytest.param(adds("kind-of-blue-1959"), "kind-of-blue-1959", id="an album already in the library"),
        pytest.param(adds("a-love-supreme-1965", "a-love-supreme-1965"), "repeated", id="a repeated album"),
        pytest.param(adds(), "exactly one", id="neither abstention nor albums"),
        pytest.param(adds("a-love-supreme-1965", summary=" "), "human_summary is empty", id="an empty summary"),
        pytest.param(adds("a-love-supreme-1965", summary="Agregar\x00"), "null character", id="a null character"),
        pytest.param(adds("a-love-supreme-1965") | {"json_patch": []}, "json_patch", id="an extra field"),
    ],
)
def test_an_invalid_output_has_a_single_correction(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, output: dict[str, Any], error: str
) -> None:
    selected_ids = ["a-love-supreme-1965", "kind-of-blue-1959"]
    llm.answers(output)
    llm.answers(adds("a-love-supreme-1965"))
    assert ask(api, selected_ids=selected_ids).json()["response_type"] == "proposal"
    [failed, created] = audit_after_skill(admin)
    assert (failed[1], failed[7]["attempt"], created[1]) == ("VALIDATION_FAILED", 1, "HITL_PROPOSAL_CREATED")
    assert error in failed[7]["error"]


def test_after_two_invalid_outputs_it_abstains(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    llm.answers(adds("blue-train-1957"))
    llm.answers(adds("blue-train-1957"))

    assert ask(api).json()["reason"] == "validation_failed"
    assert len(llm.requests) == 2
    assert_there_is_no_proposal(admin)


def test_a_tool_the_skill_does_not_allow_is_never_called(
    tmp_path: Path, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    skill_file = tmp_path / "add_to_library" / "SKILL.md"
    skill_file.parent.mkdir()
    allowed = (SKILLS_DIR / "add_to_library" / "SKILL.md").read_text(encoding="utf-8")
    skill_file.write_text(allowed.replace("  - propose_add_to_library\n", ""), encoding="utf-8")
    monkeypatch.setenv("SKILLS_DIR", str(tmp_path))
    llm.answers(adds("a-love-supreme-1965"))

    with TestClient(app, raise_server_exceptions=False) as api:
        assert ask(api).status_code == 500

    assert_there_is_no_proposal(admin)


def test_if_the_library_changes_while_the_model_answers_there_is_no_proposal(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    llm.answers(adds("a-love-supreme-1965"), after_seconds=1)
    with ThreadPoolExecutor() as another_tab:
        asking = another_tab.submit(ask, api)
        while not llm.requests:
            time.sleep(0.01)
        admin.execute("INSERT INTO personal_library (listener_id, album_id) VALUES ('ariel', 'a-love-supreme-1965')")
        response = asking.result()

    assert response.status_code == 409
    assert response.json()["detail"]["reason"] == "patch_conflict"
    assert_there_is_no_proposal(admin)


def test_a_turn_that_runs_out_of_time_leaves_no_proposal(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TURN_TIMEOUT_SECONDS", "1")
    llm.answers(adds("a-love-supreme-1965"), after_seconds=1.5)

    assert ask(api).json()["detail"]["reason"] == "time_limit"
    time.sleep(1)  # La respuesta del modelo llega igual, pero ya nadie la espera.
    assert_there_is_no_proposal(admin)


# INTENT_RECEIVED, SKILL_LOADED y las lecturas de la Biblioteca y del álbum: la que sigue es `propose_add_to_library`.
CALLS_BEFORE_PROPOSING = 4


def test_a_proposal_that_is_being_saved_is_not_cut_by_the_time_limit(
    api: TestClient, llm: LlmStub, failing_mcp: FailingMcp, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TURN_TIMEOUT_SECONDS", "2")
    failing_mcp.calls_left, failing_mcp.failure = CALLS_BEFORE_PROPOSING, "slows down"
    llm.answers(adds("a-love-supreme-1965"), after_seconds=1)

    assert ask(api).json()["response_type"] == "proposal"


@pytest.mark.parametrize(("failure", "saved"), [("drops", 0), ("loses the answer", 1)])
def test_a_proposal_the_listener_never_saw_is_not_presented_as_a_success(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, failing_mcp: FailingMcp, failure: str, saved: int
) -> None:
    before = library_rows(admin)
    failing_mcp.calls_left, failing_mcp.failure = CALLS_BEFORE_PROPOSING, failure
    llm.answers(adds("a-love-supreme-1965"))

    response = ask(api)

    assert response.status_code == 503
    assert response.json()["detail"]["reason"] == "mcp_disabled"
    assert "HITL-" not in response.text
    # Si el MCP llegó a guardarla antes de caerse, queda pendiente: nadie conoce su id y no cambió nada.
    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"] * saved
    assert library_rows(admin) == before


# ---------- La decisión del Oyente ----------


def statuses(admin: psycopg.Connection) -> list[str]:
    return [status for (status,) in admin.execute("SELECT status FROM proposals").fetchall()]


def create_proposal(api: TestClient, llm: LlmStub) -> dict[str, Any]:
    """La respuesta `proposal` de una vuelta de `ariel`."""
    llm.answers(adds("a-love-supreme-1965"))
    body = ask(api).json()
    assert body["response_type"] == "proposal"
    return body


def decide(
    api: TestClient, proposal: str, /, approved: bool = False, listener_id: str = "ariel", **change: Any
) -> httpx.Response:
    body = {"proposal_id": proposal, "approved": approved, "reviewed_by": listener_id}
    return api.post("/cowork/approve", headers={"X-Listener-Id": listener_id}, json=body | change)


RESOLVED = {True: "COMMITTED", False: "CANCELLED_BY_HUMAN"}


def last_step(admin: psycopg.Connection, thread_id: str) -> tuple:
    return admin.execute(
        "SELECT max((metadata->>'step')::int) FROM langgraph.checkpoints WHERE thread_id = %s", [thread_id]
    ).fetchone()


def test_cancelling_resolves_the_proposal_and_changes_nothing(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = library_rows(admin)
    created = create_proposal(api, llm)
    trace_id, proposal_id = created["trace_id"], created["proposal"]["proposal_id"]
    [paused_at] = last_step(admin, proposal_id)

    response = decide(api, proposal_id)

    assert response.status_code == 200
    assert response.json() == {"status": "CANCELLED_BY_HUMAN", "proposal_id": proposal_id, "trace_id": trace_id}
    assert admin.execute("SELECT status, reviewed_by, resolved_at IS NOT NULL FROM proposals").fetchall() == [
        ("CANCELLED_BY_HUMAN", "ariel", True)
    ]
    assert library_rows(admin) == before

    # El grafo siguió desde el freno, en el mismo hilo: `human_gate` y `resolve_proposal`.
    assert last_step(admin, proposal_id) == (paused_at + 2,)
    # Reanudar no repite nada: una sola llamada al modelo y una sola Propuesta creada.
    assert len(llm.requests) == 1
    [creation, cancellation] = audit_after_skill(admin)
    assert creation[1] == "HITL_PROPOSAL_CREATED"
    assert cancellation == (
        trace_id, "HITL_CANCELLED", "ariel", "add_to_library", "cancel_proposal", proposal_id, "ariel", {},
    )


@pytest.mark.parametrize(
    ("header", "reviewed_by"), [("nicolas", "nicolas"), ("nicolas", "ariel"), ("ariel", "nicolas")]
)
@pytest.mark.parametrize("approved", [True, False])
def test_only_its_owner_resolves_a_proposal(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, header: str, reviewed_by: str, approved: bool
) -> None:
    proposal_id = create_proposal(api, llm)["proposal"]["proposal_id"]

    response = decide(api, proposal_id, approved, header, reviewed_by=reviewed_by)

    assert response.status_code == 403
    assert response.json()["detail"]["reason"] == "forbidden_listener"
    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"]


def test_an_unknown_proposal_cannot_be_resolved(api: TestClient) -> None:
    response = decide(api, "HITL-00000000")

    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail["reason"] == "unknown_proposal"
    assert uuid.UUID(detail["trace_id"]).version == 4


@pytest.mark.parametrize("first", [True, False])
@pytest.mark.parametrize("approved", [True, False])
def test_a_proposal_is_resolved_only_once(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, first: bool, approved: bool
) -> None:
    created = create_proposal(api, llm)
    proposal_id = created["proposal"]["proposal_id"]
    decide(api, proposal_id, first)
    resolved = (library_rows(admin), statuses(admin), audit_after_skill(admin))

    response = decide(api, proposal_id, approved)

    assert response.status_code == 409
    detail = response.json()["detail"]
    assert (detail["reason"], detail["trace_id"]) == ("proposal_already_resolved", created["trace_id"])
    assert (library_rows(admin), statuses(admin), audit_after_skill(admin)) == resolved


def test_two_simultaneous_decisions_resolve_it_once(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    proposal_id = create_proposal(api, llm)["proposal"]["proposal_id"]

    with ThreadPoolExecutor() as tabs:
        responses = list(tabs.map(lambda _: decide(api, proposal_id), range(4)))

    assert sorted(response.status_code for response in responses) == [200, 409, 409, 409]
    assert [row[1] for row in audit_after_skill(admin)].count("HITL_CANCELLED") == 1


@pytest.mark.parametrize(
    "change",
    [
        {"proposal_id": "8F3A19C2"},
        {"approved": "false"},
        {"approved": None},
        {"reviewed_by": None},
        {"json_patch": []},
    ],
    ids=str,
)
def test_a_decision_outside_the_contract_is_rejected(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, change: dict[str, Any]
) -> None:
    proposal_id = create_proposal(api, llm)["proposal"]["proposal_id"]

    assert decide(api, proposal_id, **change).status_code == 422
    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"]


def test_an_unknown_listener_cannot_decide(api: TestClient) -> None:
    response = decide(api, "HITL-00000000", listener_id="oyente-demo")

    assert response.status_code == 400
    assert response.json()["detail"]["reason"] == "unknown_listener"


@pytest.mark.parametrize("approved", [True, False])
def test_with_the_mcp_off_the_proposal_stays_pending_until_it_is_back(
    api: TestClient,
    admin: psycopg.Connection,
    llm: LlmStub,
    stopped_mcp_url: str,
    approved: bool,
) -> None:
    proposal_id = create_proposal(api, llm)["proposal"]["proposal_id"]

    with pytest.MonkeyPatch.context() as switched_off:
        switched_off.setenv("MCP_URL", stopped_mcp_url)
        response = decide(api, proposal_id, approved)

    assert response.status_code == 503
    assert response.json()["detail"]["reason"] == "mcp_disabled"
    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"]
    assert decide(api, proposal_id, approved).json()["status"] == RESOLVED[approved]


@pytest.mark.parametrize("second", [True, False])
@pytest.mark.parametrize("first", [True, False])
@pytest.mark.parametrize("checkpoint", ["kept", "lost"])
def test_if_the_mcp_fails_during_the_decision_it_can_be_taken_again(
    api: TestClient,
    admin: psycopg.Connection,
    llm: LlmStub,
    mcp_url: str,
    failing_mcp: FailingMcp,
    first: bool,
    second: bool,
    checkpoint: str,
) -> None:
    before = library_rows(admin)
    failing_mcp.calls_left = CALLS_BEFORE_PROPOSING + 1
    created = create_proposal(api, llm)
    proposal_id = created["proposal"]["proposal_id"]

    # El grafo ya se había reanudado: el freno quedó atrás, y lo que faltó es la Tool.
    response = decide(api, proposal_id, first)

    assert response.status_code == 503
    assert response.json()["detail"]["trace_id"] == created["trace_id"]
    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"]
    assert library_rows(admin) == before
    if checkpoint == "lost":
        lose_checkpoint(admin, proposal_id)
    with pytest.MonkeyPatch.context() as recovered:
        recovered.setenv("MCP_URL", mcp_url)
        # Vale la decisión de ahora, no la del intento que falló.
        assert decide(api, proposal_id, second).json()["status"] == RESOLVED[second]
    assert statuses(admin) == [RESOLVED[second]]
    assert len(library_rows(admin)) == len(before) + second


def lose_checkpoint(admin: psycopg.Connection, proposal_id: str) -> None:
    for table in ["checkpoints", "checkpoint_blobs", "checkpoint_writes"]:
        deleted = admin.execute(f"DELETE FROM langgraph.{table} WHERE thread_id = %s", [proposal_id])
        assert deleted.rowcount > 0


@pytest.mark.parametrize("approved", [True, False])
def test_a_proposal_is_resolved_even_if_the_graph_lost_its_checkpoint(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, approved: bool
) -> None:
    created = create_proposal(api, llm)
    proposal_id = created["proposal"]["proposal_id"]
    lose_checkpoint(admin, proposal_id)

    response = decide(api, proposal_id, approved)

    assert response.json()["status"] == RESOLVED[approved]
    assert response.json()["trace_id"] == created["trace_id"]
    assert statuses(admin) == [RESOLVED[approved]]


def test_a_proposal_can_be_cancelled_after_its_skill_is_disabled(
    api: TestClient, tmp_path: Path, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    proposal_id = create_proposal(api, llm)["proposal"]["proposal_id"]
    skill_file = tmp_path / "add_to_library" / "SKILL.md"
    skill_file.parent.mkdir()
    enabled = (SKILLS_DIR / "add_to_library" / "SKILL.md").read_text(encoding="utf-8")
    skill_file.write_text(enabled.replace("enabled: true", "enabled: false"), encoding="utf-8")
    monkeypatch.setenv("SKILLS_DIR", str(tmp_path))

    with TestClient(app) as restarted:
        assert decide(restarted, proposal_id).status_code == 200


# ---------- Aprobar un alta ----------


def read_library(api: TestClient, listener_id: str = "ariel") -> dict[str, Any]:
    return api.get("/api/library", headers={"X-Listener-Id": listener_id}).json()


def test_approving_adds_the_albums_in_a_single_change(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = read_library(api)
    created = create_proposal(api, llm)
    trace_id, proposal_id = created["trace_id"], created["proposal"]["proposal_id"]
    [paused_at] = last_step(admin, proposal_id)

    response = decide(api, proposal_id, approved=True)

    assert response.status_code == 200
    body = response.json()
    added_at = body["json_patch"][0]["value"]["added_at"]
    json_patch = [
        {
            "op": "add",
            "path": "/library/a-love-supreme-1965",
            "value": {
                "title": "A Love Supreme",
                "artist": "John Coltrane",
                "added_at": added_at,
                "proposal_id": proposal_id,
            },
        }
    ]
    assert body == {
        "status": "COMMITTED", "proposal_id": proposal_id, "trace_id": trace_id, "json_patch": json_patch,
    }

    [(status, reviewed_by, resolved_at)] = admin.execute(
        "SELECT status, reviewed_by, resolved_at FROM proposals"
    ).fetchall()
    assert (status, reviewed_by) == ("COMMITTED", "ariel")
    assert admin.execute(
        "SELECT listener_id, album_id, added_at FROM personal_library WHERE proposal_id = %s", [proposal_id]
    ).fetchall() == [("ariel", "a-love-supreme-1965", resolved_at)]
    assert datetime.fromisoformat(added_at) == resolved_at

    assert jsonpatch.apply_patch(before, body["json_patch"]) == read_library(api)

    assert last_step(admin, proposal_id) == (paused_at + 2,)
    assert len(llm.requests) == 1
    [creation, approval, commit] = audit_after_skill(admin)
    assert creation[1] == "HITL_PROPOSAL_CREATED"
    who = ("ariel", "add_to_library", "confirm_add_to_library", proposal_id, "ariel")
    assert approval == (trace_id, "HITL_APPROVED", *who, {})
    selected_ids = ["a-love-supreme-1965"]
    detail = {"selected_ids": selected_ids, "json_patch": json_patch, "skill_version": "1.0.0"}
    assert commit == (trace_id, "MCP_TOOL_COMMITTED", *who, detail)


@pytest.mark.parametrize("already_there", [["kind-of-blue-1959", "folk-singer-1964"], []], ids=["some", "none"])
def test_the_committed_patch_leads_exactly_to_the_next_library(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, already_there: list[str]
) -> None:
    admin.execute(
        "DELETE FROM personal_library WHERE listener_id = 'ariel' AND album_id <> ALL(%s)", [already_there]
    )
    before = read_library(api)
    # Por título van al revés que por id: el documento tiene que quedar en el orden del patch.
    selected_ids = ["idle-moments-1963", "i-left-my-blues-in-san-francisco-1967"]
    llm.answers(adds(*selected_ids))
    proposal = ask(api, selected_ids=selected_ids).json()["proposal"]

    json_patch = decide(api, proposal["proposal_id"], approved=True).json()["json_patch"]

    after = read_library(api)
    assert after["library"].keys() == {*already_there, *selected_ids}
    applied = jsonpatch.apply_patch(before, json_patch)
    assert applied == after
    assert list(applied["library"]) == list(after["library"])
    # Es el mismo patch de la Propuesta: lo único que cambia es `added_at`.
    for operation in json_patch:
        assert operation["value"]["added_at"] is not None
        operation["value"]["added_at"] = None
    assert json_patch == proposal["json_patch"]


def test_simultaneous_approvals_make_a_single_change(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = len(library_rows(admin))
    proposal_id = create_proposal(api, llm)["proposal"]["proposal_id"]

    with ThreadPoolExecutor() as tabs:
        responses = list(tabs.map(lambda _: decide(api, proposal_id, approved=True), range(4)))

    [*others, winner] = sorted(responses, key=lambda response: response.status_code, reverse=True)
    assert winner.json()["status"] == "COMMITTED"
    assert [(other.status_code, other.json()["detail"]["reason"]) for other in others] == [
        (409, "proposal_already_resolved")
    ] * 3
    assert len(library_rows(admin)) == before + 1
    stages = [row[1] for row in audit_after_skill(admin)]
    assert (stages.count("HITL_APPROVED"), stages.count("MCP_TOOL_COMMITTED")) == (1, 1)


@pytest.mark.parametrize("late", [True, False])
def test_a_decision_that_arrives_as_another_one_ends_does_not_take_its_result(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch, late: bool
) -> None:
    proposal_id = create_proposal(api, llm)["proposal"]["proposal_id"]
    agent = app.state.agent
    read_state, late_has_read, other_ended = agent.aget_state, Event(), Event()

    async def read_state_and_wait(config: Any) -> Any:
        """La tardía ve el grafo en pausa, y recién sigue cuando la otra ya lo terminó."""
        state = await read_state(config)
        if not late_has_read.is_set():
            late_has_read.set()
            await asyncio.to_thread(other_ended.wait, 10)
        return state

    monkeypatch.setattr(agent, "aget_state", read_state_and_wait)
    with ThreadPoolExecutor() as another_tab:
        deciding = another_tab.submit(decide, api, proposal_id, late)
        assert late_has_read.wait(10)
        assert decide(api, proposal_id, approved=True).json()["status"] == "COMMITTED"
        other_ended.set()
        response = deciding.result()

    assert (response.status_code, response.json().get("detail", {}).get("reason")) == (
        409, "proposal_already_resolved",
    )
    assert statuses(admin) == ["COMMITTED"]


def test_two_proposals_for_the_same_album_add_it_once(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = len(library_rows(admin))
    proposal_ids = [create_proposal(api, llm)["proposal"]["proposal_id"] for _ in range(2)]

    with ThreadPoolExecutor() as tabs:
        responses = list(tabs.map(lambda proposal_id: decide(api, proposal_id, approved=True), proposal_ids))

    [committed, conflict] = sorted(responses, key=lambda response: response.status_code)
    assert committed.json()["status"] == "COMMITTED"
    assert (conflict.status_code, conflict.json()["detail"]["reason"]) == (409, "patch_conflict")
    assert sorted(statuses(admin)) == ["AWAITING_HUMAN_APPROVAL", "COMMITTED"]
    assert len(library_rows(admin)) == before + 1


def test_if_an_album_is_already_there_nothing_is_added(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    selected_ids = ["moanin-1958", "blue-train-1957"]
    llm.answers(adds(*selected_ids))
    created = ask(api, selected_ids=selected_ids).json()
    proposal_id = created["proposal"]["proposal_id"]
    admin.execute("INSERT INTO personal_library (listener_id, album_id) VALUES ('ariel', 'moanin-1958')")
    before = library_rows(admin)

    response = decide(api, proposal_id, approved=True)

    assert_patch_conflict(admin, response, created["trace_id"], before)
    # Sigue pendiente: todavía se puede cancelar, o aprobar si el choque desaparece.
    admin.execute("DELETE FROM personal_library WHERE album_id = 'moanin-1958' AND listener_id = 'ariel'")
    assert decide(api, proposal_id, approved=True).json()["status"] == "COMMITTED"


@pytest.mark.parametrize(
    "operation",
    [
        {"op": "add", "path": "/library/blue-train-1957", "value": {}},
        {"op": "remove", "path": "/library/kind-of-blue-1959"},
        {"op": "remove", "path": "/library/a-love-supreme-1965"},
        {"op": "replace", "path": "/library", "value": {}},
        {"op": "add", "path": "/library/a-love-supreme-1965/title", "value": "Otro"},
    ],
    ids=str,
)
def test_a_patch_that_goes_beyond_the_selection_is_not_applied(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, operation: dict[str, Any]
) -> None:
    created = create_proposal(api, llm)
    admin.execute("UPDATE proposals SET json_patch = json_patch || %s", [Jsonb([operation])])
    before = library_rows(admin)

    response = decide(api, created["proposal"]["proposal_id"], approved=True)

    assert_patch_conflict(admin, response, created["trace_id"], before)


def assert_patch_conflict(
    admin: psycopg.Connection, response: httpx.Response, trace_id: str, library_before: list[tuple]
) -> None:
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert (detail["reason"], detail["trace_id"]) == ("patch_conflict", trace_id)
    assert library_rows(admin) == library_before
    assert admin.execute("SELECT status, reviewed_by, resolved_at FROM proposals").fetchall() == [
        ("AWAITING_HUMAN_APPROVAL", None, None)
    ]
    assert [row[1] for row in audit_after_skill(admin)] == ["HITL_PROPOSAL_CREATED"]


@pytest.mark.parametrize("retry", [True, False])
@pytest.mark.parametrize("failure", ["loses the answer", "loses one answer"])
def test_an_approval_whose_answer_was_lost_is_not_applied_twice(
    api: TestClient,
    admin: psycopg.Connection,
    llm: LlmStub,
    mcp_url: str,
    failing_mcp: FailingMcp,
    failure: str,
    retry: bool,
) -> None:
    before = read_library(api)
    failing_mcp.calls_left, failing_mcp.failure = CALLS_BEFORE_PROPOSING + 1, failure
    created = create_proposal(api, llm)
    proposal_id = created["proposal"]["proposal_id"]

    response = decide(api, proposal_id, approved=True)

    # El MCP guardó el cambio y se cayó antes de contestar: la API no puede afirmar ni que sí ni que no.
    assert_unconfirmed(response, created["trace_id"])
    assert statuses(admin) == ["COMMITTED"]
    with pytest.MonkeyPatch.context() as recovered:
        recovered.setenv("MCP_URL", mcp_url)
        again = decide(api, proposal_id, retry)
    # Al volver a decidir, la webapp se entera de que ya estaba resuelta y vuelve a leer la Biblioteca personal.
    assert (again.status_code, again.json()["detail"]["reason"]) == (409, "proposal_already_resolved")
    assert read_library(api)["library"].keys() == {*before["library"], "a-love-supreme-1965"}
    assert statuses(admin) == ["COMMITTED"]


def test_an_approval_that_takes_too_long_never_contradicts_the_library(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    created = create_proposal(api, llm)
    proposal_id = created["proposal"]["proposal_id"]
    monkeypatch.setattr("app.api.mcp.CALL_TIMEOUT_SECONDS", 1)

    with admin.transaction():
        admin.execute("SELECT * FROM proposals FOR UPDATE")
        response = decide(api, proposal_id, approved=True)
    assert_unconfirmed(response, created["trace_id"])

    # Al soltarse la fila, la aprobación vieja puede aplicarse sola. El reintento espera a que termine.
    again = decide(api, proposal_id, approved=True)
    if again.status_code == 409:
        assert again.json()["detail"]["reason"] == "proposal_already_resolved"
    else:
        assert again.json()["status"] == "COMMITTED"
    assert statuses(admin) == ["COMMITTED"]
    assert "a-love-supreme-1965" in read_library(api)["library"]
    assert [row[1] for row in audit_after_skill(admin)].count("MCP_TOOL_COMMITTED") == 1


def assert_unconfirmed(response: httpx.Response, trace_id: str) -> None:
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert (detail["reason"], detail["trace_id"]) == ("mcp_disabled", trace_id)
    assert "no sabemos si tu decisión llegó a aplicarse" in detail["message"]


# ---------- Las Tools, sin FastAPI adelante ----------


def call(mcp_url: str, tool: str, arguments: dict[str, Any]) -> CallToolResult:
    async def call() -> CallToolResult:
        async with Client(f"{mcp_url}/mcp") as client:
            return await client.call_tool(tool, arguments, raise_on_error=False)

    return asyncio.run(call())


PROPOSAL_REQUEST = {
    "proposal_id": "HITL-8F3A19C2",
    "trace_id": "6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44",
    "listener_id": "ariel",
    "skill_version": "1.0.0",
    "selected_ids": ["a-love-supreme-1965", "kind-of-blue-1959"],
    "album_ids": ["a-love-supreme-1965"],
    "human_summary": SUMMARY,
}


@pytest.mark.parametrize(
    "change",
    [
        {"album_ids": []},
        {"album_ids": ["blue-train-1957"]},  # No está seleccionado.
        {"album_ids": ["kind-of-blue-1959"]},  # Ya está en la Biblioteca personal.
        {"album_ids": ["a-love-supreme-1965", "a-love-supreme-1965"]},
        {"album_ids": ["thriller-1982"], "selected_ids": ["thriller-1982"]},
        {"human_summary": ""},
        {"proposal_id": "8F3A19C2"},
        {"status": "COMMITTED"},
    ],
    ids=str,
)
def test_the_tool_rejects_a_proposal_that_breaks_the_rules(
    mcp_url: str, admin: psycopg.Connection, change: dict[str, Any]
) -> None:
    assert call(mcp_url, "propose_add_to_library", {"request": PROPOSAL_REQUEST | change}).is_error
    assert statuses(admin) == []


def test_the_tool_only_cancels_for_the_owner(mcp_url: str, admin: psycopg.Connection) -> None:
    assert not call(mcp_url, "propose_add_to_library", {"request": PROPOSAL_REQUEST}).is_error

    result = call(mcp_url, "cancel_proposal", {"proposal_id": "HITL-8F3A19C2", "reviewed_by": "nicolas"})

    assert (result.is_error, result.content[0].text) == (True, "forbidden_listener")
    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"]


def test_the_tool_only_approves_for_the_owner(mcp_url: str, admin: psycopg.Connection) -> None:
    before = library_rows(admin)
    assert not call(mcp_url, "propose_add_to_library", {"request": PROPOSAL_REQUEST}).is_error

    result = call(mcp_url, "confirm_add_to_library", {"proposal_id": "HITL-8F3A19C2", "reviewed_by": "nicolas"})

    assert (result.is_error, result.content[0].text) == (True, "forbidden_listener")
    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"]
    assert library_rows(admin) == before

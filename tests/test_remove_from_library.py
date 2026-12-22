"""Quitar de la Biblioteca personal en la frontera HTTP: lo propio de la baja.

Lo que no depende del tipo de Propuesta (el freno, las fallas del MCP, los permisos de la API) está probado en
`test_add_to_library.py`.
"""

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
import jsonpatch
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb

from database_rows import audit_after_skill
from library_change import (
    assert_patch_conflict,
    assert_there_is_no_proposal,
    call_tool,
    decide,
    library_rows,
    read_library,
    statuses,
)
from llm_stub import LlmStub

pytestmark = pytest.mark.usefixtures("mcp_url")

INTENT = {
    "selected_ids": ["folk-singer-1964"],
    "current_view": "personal_library",
    "human_intent": "quitá los discos seleccionados de mi biblioteca",
    "constraints": {"max_recommendations": 3},
}
SUMMARY = "Quitar Folk Singer de tu Biblioteca personal."
REMOVE_FOLK_SINGER = [{"op": "remove", "path": "/library/folk-singer-1964"}]


def ask(api: TestClient, **change: Any) -> httpx.Response:
    return api.post("/cowork/intent", headers={"X-Listener-Id": "ariel"}, json=INTENT | change)


def removes(*album_ids: str, summary: str = SUMMARY) -> dict[str, Any]:
    """Una salida `RemoveFromLibraryOutput` del modelo."""
    return {"abstention": None, "album_ids": list(album_ids), "human_summary": summary}


def create_proposal(api: TestClient, llm: LlmStub, *album_ids: str) -> dict[str, Any]:
    """La respuesta `proposal` de una vuelta de `ariel` que selecciona esos álbumes."""
    llm.answers(removes(*album_ids))
    body = ask(api, selected_ids=list(album_ids)).json()
    assert body["response_type"] == "proposal"
    return body


# ---------- La Propuesta ----------


def test_the_agent_prepares_a_removal_and_changes_nothing(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = library_rows(admin)
    llm.answers(removes("folk-singer-1964"))

    response = ask(api)

    assert response.status_code == 200
    body = response.json()
    trace_id, proposal_id = body["trace_id"], body["proposal"]["proposal_id"]
    assert body == {
        "response_type": "proposal",
        "trace_id": trace_id,
        "skill": "remove_from_library",
        "ui_component": "HITL_DIFF_CARD",
        "proposal": {
            "proposal_id": proposal_id,
            "status": "AWAITING_HUMAN_APPROVAL",
            "human_summary": SUMMARY,
            "diffs": [
                {
                    "id": "folk-singer-1964",
                    "field": "in_personal_library",
                    "current_value": True,
                    "proposed_value": False,
                    "album": {"title": "Folk Singer", "artist": "Muddy Waters"},
                }
            ],
            "json_patch": REMOVE_FOLK_SINGER,
        },
    }

    assert library_rows(admin) == before
    assert admin.execute(
        "SELECT id, listener_id, operation_type, status, proposed_payload, current_value, proposed_value, json_patch,"
        " skill, skill_version, selected_ids FROM proposals"
    ).fetchall() == [
        (
            proposal_id,
            "ariel",
            "remove_from_library",
            "AWAITING_HUMAN_APPROVAL",
            ["folk-singer-1964"],
            ["folk-singer-1964", "kind-of-blue-1959"],
            ["kind-of-blue-1959"],
            REMOVE_FOLK_SINGER,
            "remove_from_library",
            "1.0.0",
            ["folk-singer-1964"],
        )
    ]
    detail = {"selected_ids": ["folk-singer-1964"], "json_patch": REMOVE_FOLK_SINGER, "skill_version": "1.0.0"}
    assert audit_after_skill(admin) == [
        (
            trace_id,
            "HITL_PROPOSAL_CREATED",
            "ariel",
            "remove_from_library",
            "propose_remove_from_library",
            proposal_id,
            None,
            detail,
        )
    ]


def test_the_model_receives_the_selection_and_the_library(api: TestClient, llm: LlmStub) -> None:
    llm.answers(removes("folk-singer-1964"))

    ask(api, selected_ids=["folk-singer-1964", "moanin-1958"], current_view="album_detail")

    [request] = llm.requests
    assert request["temperature"] == 0
    assert request["response_format"]["json_schema"]["name"] == "RemoveFromLibraryOutput"
    system, user = request["messages"]
    assert system["content"].startswith("# Remove from library")
    context = json.loads(user["content"])
    assert [album["title"] for album in context["selected_albums"]] == ["Folk Singer", "Moanin'"]
    assert context["library"].keys() == {"kind-of-blue-1959", "folk-singer-1964"}


def test_with_nothing_in_the_library_it_abstains_without_calling_the_model(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    body = ask(api, selected_ids=["moanin-1958", "blue-train-1957"], current_view="album_detail").json()

    assert body == {
        "response_type": "abstention",
        "trace_id": body["trace_id"],
        "skill": "remove_from_library",
        "reason": "not_in_library",
        "message": "Ninguno de los discos que seleccionaste está en tu Biblioteca personal.",
    }
    assert llm.requests == []
    [event] = audit_after_skill(admin)
    assert (event[1], event[3], event[7]) == ("ABSTENTION", "remove_from_library", {"reason": "not_in_library"})
    assert_there_is_no_proposal(admin)


@pytest.mark.parametrize(
    ("output", "error"),
    [
        pytest.param(removes("kind-of-blue-1959"), "kind-of-blue-1959", id="an album that was not selected"),
        pytest.param(removes("moanin-1958"), "moanin-1958", id="an album that is not in the library"),
        pytest.param(removes("folk-singer-1964", "folk-singer-1964"), "repeated", id="a repeated album"),
        pytest.param(removes(), "exactly one", id="neither abstention nor albums"),
        pytest.param(removes("folk-singer-1964", summary=" "), "human_summary is empty", id="an empty summary"),
    ],
)
def test_an_invalid_output_has_a_single_correction(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, output: dict[str, Any], error: str
) -> None:
    llm.answers(output)
    llm.answers(removes("folk-singer-1964"))

    body = ask(api, selected_ids=["folk-singer-1964", "moanin-1958"], current_view="album_detail").json()

    assert body["proposal"]["json_patch"] == REMOVE_FOLK_SINGER
    [failed, created] = audit_after_skill(admin)
    assert (failed[1], created[1]) == ("VALIDATION_FAILED", "HITL_PROPOSAL_CREATED")
    assert error in failed[7]["error"]


# ---------- La decisión del Oyente ----------


def test_approving_removes_the_albums_in_a_single_change(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before, rows_before = read_library(api), library_rows(admin)
    created = create_proposal(api, llm, "folk-singer-1964")
    trace_id, proposal_id = created["trace_id"], created["proposal"]["proposal_id"]

    response = decide(api, proposal_id, approved=True)

    assert response.status_code == 200
    assert response.json() == {
        "status": "COMMITTED", "proposal_id": proposal_id, "trace_id": trace_id, "json_patch": REMOVE_FOLK_SINGER,
    }
    assert admin.execute("SELECT status, reviewed_by, resolved_at IS NOT NULL FROM proposals").fetchall() == [
        ("COMMITTED", "ariel", True)
    ]
    # Los demás Oyentes también tienen *Folk Singer*, y lo conservan.
    assert library_rows(admin) == [row for row in rows_before if row[:2] != ("ariel", "folk-singer-1964")]
    assert jsonpatch.apply_patch(before, response.json()["json_patch"]) == read_library(api)

    assert len(llm.requests) == 1
    [creation, approval, commit] = audit_after_skill(admin)
    assert creation[1] == "HITL_PROPOSAL_CREATED"
    who = ("ariel", "remove_from_library", "confirm_remove_from_library", proposal_id, "ariel")
    assert approval == (trace_id, "HITL_APPROVED", *who, {})
    detail = {"selected_ids": ["folk-singer-1964"], "json_patch": REMOVE_FOLK_SINGER, "skill_version": "1.0.0"}
    assert commit == (trace_id, "MCP_TOOL_COMMITTED", *who, detail)


def test_running_the_seed_again_does_not_bring_back_a_removed_album(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    proposal_id = create_proposal(api, llm, "folk-singer-1964")["proposal"]["proposal_id"]
    assert decide(api, proposal_id, approved=True).json()["status"] == "COMMITTED"
    before = library_rows(admin)

    subprocess.run([sys.executable, "-m", "app.seed"], check=True)

    assert library_rows(admin) == before


def test_several_albums_leave_together(api: TestClient, llm: LlmStub) -> None:
    before = read_library(api)
    proposal = create_proposal(api, llm, "kind-of-blue-1959", "folk-singer-1964")["proposal"]
    assert [(diff["id"], diff["current_value"], diff["proposed_value"]) for diff in proposal["diffs"]] == [
        ("kind-of-blue-1959", True, False),
        ("folk-singer-1964", True, False),
    ]

    json_patch = decide(api, proposal["proposal_id"], approved=True).json()["json_patch"]

    assert json_patch == proposal["json_patch"]
    assert jsonpatch.apply_patch(before, json_patch) == read_library(api) == {"library": {}}


def test_an_album_the_agent_added_can_be_removed(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    before = read_library(api)
    added = {"abstention": None, "album_ids": ["moanin-1958"], "human_summary": "Agregar Moanin'."}
    llm.answers(added)
    adding = ask(api, selected_ids=["moanin-1958"], current_view="catalog", human_intent="agregá este").json()
    decide(api, adding["proposal"]["proposal_id"], approved=True)
    llm.answers(removes("moanin-1958"))
    removing = ask(api, selected_ids=["moanin-1958"]).json()

    assert decide(api, removing["proposal"]["proposal_id"], approved=True).json()["status"] == "COMMITTED"

    assert read_library(api) == before
    assert statuses(admin) == ["COMMITTED", "COMMITTED"]


def test_cancelling_a_removal_changes_nothing(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    before = library_rows(admin)
    created = create_proposal(api, llm, "folk-singer-1964")
    trace_id, proposal_id = created["trace_id"], created["proposal"]["proposal_id"]

    response = decide(api, proposal_id, approved=False)

    assert response.json() == {"status": "CANCELLED_BY_HUMAN", "proposal_id": proposal_id, "trace_id": trace_id}
    assert statuses(admin) == ["CANCELLED_BY_HUMAN"]
    assert library_rows(admin) == before
    assert audit_after_skill(admin)[1] == (
        trace_id, "HITL_CANCELLED", "ariel", "remove_from_library", "cancel_proposal", proposal_id, "ariel", {},
    )


def test_if_an_album_is_already_gone_nothing_is_removed(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    created = create_proposal(api, llm, "kind-of-blue-1959", "folk-singer-1964")
    proposal_id = created["proposal"]["proposal_id"]
    admin.execute("DELETE FROM personal_library WHERE listener_id = 'ariel' AND album_id = 'folk-singer-1964'")
    before = library_rows(admin)

    response = decide(api, proposal_id, approved=True)

    assert_patch_conflict(admin, response, created["trace_id"], before)
    # Sigue pendiente: todavía se puede cancelar.
    assert decide(api, proposal_id, approved=False).json()["status"] == "CANCELLED_BY_HUMAN"


@pytest.mark.parametrize(
    "operation",
    [
        {"op": "remove", "path": "/library/kind-of-blue-1959"},
        {"op": "add", "path": "/library/folk-singer-1964", "value": {}},
        {"op": "remove", "path": "/library"},
    ],
    ids=str,
)
def test_a_patch_that_goes_beyond_the_selection_is_not_applied(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, operation: dict[str, Any]
) -> None:
    created = create_proposal(api, llm, "folk-singer-1964")
    admin.execute("UPDATE proposals SET json_patch = json_patch || %s", [Jsonb([operation])])
    before = library_rows(admin)

    response = decide(api, created["proposal"]["proposal_id"], approved=True)

    assert_patch_conflict(admin, response, created["trace_id"], before)


def test_a_removal_is_applied_only_once(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    before = len(library_rows(admin))
    proposal_id = create_proposal(api, llm, "folk-singer-1964")["proposal"]["proposal_id"]

    with ThreadPoolExecutor() as tabs:
        responses = list(tabs.map(lambda _: decide(api, proposal_id, approved=True), range(4)))

    [winner, *others] = sorted(responses, key=lambda response: response.status_code)
    assert winner.json()["status"] == "COMMITTED"
    assert [(other.status_code, other.json()["detail"]["reason"]) for other in others] == [
        (409, "proposal_already_resolved")
    ] * 3
    assert len(library_rows(admin)) == before - 1


def test_two_removals_of_the_same_album_apply_once(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    before = len(library_rows(admin))
    proposal_ids = [create_proposal(api, llm, "folk-singer-1964")["proposal"]["proposal_id"] for _ in range(2)]

    with ThreadPoolExecutor() as tabs:
        responses = list(tabs.map(lambda proposal_id: decide(api, proposal_id, approved=True), proposal_ids))

    [committed, conflict] = sorted(responses, key=lambda response: response.status_code)
    assert committed.json()["status"] == "COMMITTED"
    assert (conflict.status_code, conflict.json()["detail"]["reason"]) == (409, "patch_conflict")
    assert sorted(statuses(admin)) == ["AWAITING_HUMAN_APPROVAL", "COMMITTED"]
    assert len(library_rows(admin)) == before - 1


# ---------- Las Tools, sin FastAPI adelante ----------


PROPOSAL_REQUEST = {
    "proposal_id": "HITL-8F3A19C2",
    "trace_id": "6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44",
    "listener_id": "ariel",
    "skill_version": "1.0.0",
    "selected_ids": ["folk-singer-1964", "moanin-1958"],
    "album_ids": ["folk-singer-1964"],
    "human_summary": SUMMARY,
}


@pytest.mark.parametrize(
    "album_ids",
    [
        [],
        ["kind-of-blue-1959"],  # No está seleccionado.
        ["moanin-1958"],  # No está en la Biblioteca personal.
        ["folk-singer-1964", "moanin-1958"],
    ],
    ids=str,
)
def test_the_tool_rejects_a_removal_that_breaks_the_rules(
    mcp_url: str, admin: psycopg.Connection, album_ids: list[str]
) -> None:
    request = PROPOSAL_REQUEST | {"album_ids": album_ids}
    assert call_tool(mcp_url, "propose_remove_from_library", {"request": request}).is_error
    assert statuses(admin) == []


@pytest.mark.parametrize(
    ("tool", "reviewed_by"),
    [("confirm_remove_from_library", "nicolas"), ("confirm_add_to_library", "ariel")],
    ids=["another listener", "the other operation"],
)
def test_the_tools_do_not_confirm_a_removal_that_is_not_theirs(
    mcp_url: str, admin: psycopg.Connection, tool: str, reviewed_by: str
) -> None:
    before = library_rows(admin)
    assert not call_tool(mcp_url, "propose_remove_from_library", {"request": PROPOSAL_REQUEST}).is_error

    assert call_tool(mcp_url, tool, {"proposal_id": "HITL-8F3A19C2", "reviewed_by": reviewed_by}).is_error

    assert statuses(admin) == ["AWAITING_HUMAN_APPROVAL"]
    assert library_rows(admin) == before

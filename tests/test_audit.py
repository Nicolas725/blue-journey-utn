"""La Tool `log_event`: cómo FastAPI deja sus etapas en la auditoría, llamando directo al MCP."""

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

import psycopg
import pytest
from fastmcp import Client
from fastmcp.client.client import CallToolResult

TRACE_ID = "6f1c2f0e-5d5b-4c8e-9a53-0d7c1b2a3f44"
EVENT = {
    "trace_id": TRACE_ID,
    "stage": "SKILL_LOADED",
    "listener_id": "ariel",
    "skill": "add_to_library",
    "mcp_tool": "propose_add_to_library",
    "proposal_id": "HITL-8F3A19C2",
    "reviewed_by": "ariel",
    "detail": {"skill_version": "1.0.0", "selected_ids": ["a-love-supreme-1965"]},
}


def log_event(mcp_url: str, event: dict[str, Any]) -> CallToolResult:
    async def call() -> CallToolResult:
        async with Client(f"{mcp_url}/mcp") as client:
            return await client.call_tool("log_event", event, raise_on_error=False)

    return asyncio.run(call())


def audit_rows(admin: psycopg.Connection) -> list[tuple]:
    return admin.execute(
        "SELECT trace_id::text, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail"
        " FROM audit_log ORDER BY id"
    ).fetchall()


def test_log_event_stores_the_event_and_the_database_adds_id_and_time(mcp_url: str, admin: psycopg.Connection) -> None:
    result = log_event(mcp_url, EVENT)

    assert not result.is_error, result.content
    assert audit_rows(admin) == [tuple(EVENT.values())]
    [(event_id, ts)] = admin.execute("SELECT id, ts FROM audit_log").fetchall()
    assert event_id == 1
    assert abs(datetime.now(UTC) - ts) < timedelta(seconds=30)


def test_log_event_only_needs_the_trace_and_the_stage(mcp_url: str, admin: psycopg.Connection) -> None:
    result = log_event(mcp_url, {"trace_id": TRACE_ID, "stage": "INTENT_RECEIVED"})

    assert not result.is_error, result.content
    assert audit_rows(admin) == [(TRACE_ID, "INTENT_RECEIVED", None, None, None, None, None, {})]


@pytest.mark.parametrize(
    "change",
    [
        {"trace_id": "no-es-un-uuid"},
        {"trace_id": None},
        {"stage": "OTRA_COSA"},
        # Con el MCP apagado nadie escribe en `audit_log`: esta etapa va solo al log del servidor.
        {"stage": "MCP_DISABLED"},
        {"proposal_id": "8F3A19C2"},
        {"detail": "texto suelto"},
        {"id": 7},
        {"ts": "2026-12-21T15:02:11Z"},
    ],
    ids=lambda change: "-".join(change),
)
def test_log_event_rejects_what_the_contract_does_not_allow(
    mcp_url: str, admin: psycopg.Connection, change: dict[str, Any]
) -> None:
    result = log_event(mcp_url, EVENT | change)

    assert result.is_error
    assert audit_rows(admin) == []


def test_a_switched_off_mcp_rejects_every_tool(disabled_mcp_url: str, admin: psycopg.Connection) -> None:
    async def call_every_tool() -> dict[str, CallToolResult]:
        async with Client(f"{disabled_mcp_url}/mcp") as client:
            return {
                tool.name: await client.call_tool(tool.name, {}, raise_on_error=False)
                for tool in await client.list_tools()
            }

    results = asyncio.run(call_every_tool())

    assert "log_event" in results
    for name, result in results.items():
        assert result.is_error, name
        assert "El agente/MCP está desactivado" in result.content[0].text
    assert audit_rows(admin) == []

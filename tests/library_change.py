"""Lo que comparten las pruebas de agregar y de quitar: decidir sobre una Propuesta y mirar qué cambió."""

import asyncio
from typing import Any

import httpx
import psycopg
from fastapi.testclient import TestClient
from fastmcp import Client
from fastmcp.client.client import CallToolResult


def library_rows(admin: psycopg.Connection) -> list[tuple]:
    return admin.execute("SELECT * FROM personal_library ORDER BY listener_id, album_id").fetchall()


def audit_after_skill(admin: psycopg.Connection) -> list[tuple]:
    rows = admin.execute(
        "SELECT trace_id::text, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail"
        " FROM audit_log ORDER BY id"
    ).fetchall()
    assert [row[1] for row in rows[:2]] == ["INTENT_RECEIVED", "SKILL_LOADED"]
    return rows[2:]


def assert_there_is_no_proposal(admin: psycopg.Connection) -> None:
    assert admin.execute("SELECT id FROM proposals").fetchall() == []
    assert "HITL_PROPOSAL_CREATED" not in [row[1] for row in audit_after_skill(admin)]


def statuses(admin: psycopg.Connection) -> list[str]:
    return [status for (status,) in admin.execute("SELECT status FROM proposals").fetchall()]


def decide(
    api: TestClient, proposal: str, /, approved: bool = False, listener_id: str = "ariel", **change: Any
) -> httpx.Response:
    body = {"proposal_id": proposal, "approved": approved, "reviewed_by": listener_id}
    return api.post("/cowork/approve", headers={"X-Listener-Id": listener_id}, json=body | change)


def read_library(api: TestClient, listener_id: str = "ariel") -> dict[str, Any]:
    return api.get("/api/library", headers={"X-Listener-Id": listener_id}).json()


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


def call_tool(mcp_url: str, tool: str, arguments: dict[str, Any]) -> CallToolResult:
    async def call() -> CallToolResult:
        async with Client(f"{mcp_url}/mcp") as client:
            return await client.call_tool(tool, arguments, raise_on_error=False)

    return asyncio.run(call())

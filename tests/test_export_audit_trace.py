"""`export_audit_trace.py`: toda la tabla `audit_log`, una línea por fila.

Ver docs/contratos/errores-y-auditoria.md §10.
"""

import json
from pathlib import Path
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from export_audit_trace import export_audit_trace
from proof_kit.anti_leak import exposed_keys_in
from proof_kit.output import HIDDEN, Output

TRACE = "6f1c0a52-3c1e-4d0f-9a51-0d6f5f0e7a11"
OTHER_TRACE = "0b0f3a77-51d2-4c61-8f0e-6f2f3f9d2c22"
PATCH = [{"op": "remove", "path": "/library/folk-singer-1964"}]


class PsqlStandIn:
    """`Stack.query` sin Docker: la misma consulta, envuelta igual, contra el PostgreSQL de la suite."""

    def __init__(self, connection: psycopg.Connection) -> None:
        self.connection = connection

    def query(self, sql: str) -> list[dict[str, Any]]:
        [rows] = self.connection.execute(f"SELECT coalesce(json_agg(q), '[]') FROM (\n{sql}\n) AS q").fetchone()
        return rows


def record(admin: psycopg.Connection, ts: str, stage: str, trace_id: str = TRACE, **columns: Any) -> None:
    row = {"trace_id": trace_id, "ts": ts, "stage": stage, **columns}
    row["detail"] = Jsonb(row.get("detail", {}))
    names, values = ", ".join(row), ", ".join(f"%({name})s" for name in row)
    admin.execute(f"INSERT INTO audit_log ({names}) VALUES ({values})", row)


def exported(admin: psycopg.Connection, path: Path) -> list[dict[str, Any]]:
    export_audit_trace(PsqlStandIn(admin), Output(), path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_a_row_has_the_contract_fields_and_null_where_there_is_no_data(admin, tmp_path):
    record(
        admin,
        "2026-12-21T12:02:11.5-03:00",
        "MCP_TOOL_COMMITTED",
        listener_id="ariel",
        skill="remove_from_library",
        mcp_tool="confirm_remove_from_library",
        proposal_id="HITL-8F3A19C2",
        reviewed_by="ariel",
        detail={"selected_ids": ["folk-singer-1964"], "json_patch": PATCH, "skill_version": "1.0.0"},
    )
    record(admin, "2026-12-21T15:02:12Z", "ROUTER_NO_SKILL", detail={"cause": "none"})

    committed, no_skill = exported(admin, tmp_path / "audit_trace.jsonl")

    assert list(committed.items()) == [
        ("ts", "2026-12-21T15:02:11.500000Z"),
        ("trace_id", TRACE),
        ("stage", "MCP_TOOL_COMMITTED"),
        ("listener_id", "ariel"),
        ("skill", "remove_from_library"),
        ("skill_version", "1.0.0"),
        ("mcp_tool", "confirm_remove_from_library"),
        ("proposal_id", "HITL-8F3A19C2"),
        ("selected_ids", ["folk-singer-1964"]),
        ("reviewed_by", "ariel"),
        ("json_patch", PATCH),
        ("detail", {}),
    ]
    assert list(no_skill) == list(committed)
    assert no_skill == dict.fromkeys(committed) | {
        "ts": "2026-12-21T15:02:12.000000Z",
        "trace_id": TRACE,
        "stage": "ROUTER_NO_SKILL",
        "detail": {"cause": "none"},
    }


def test_every_row_of_every_trace_goes_in_chronological_order(admin, tmp_path):
    record(admin, "2026-12-21T15:00:03Z", "SKILL_LOADED")
    record(admin, "2026-12-21T15:00:01Z", "INTENT_RECEIVED")
    record(admin, "2026-12-21T15:00:02Z", "INTENT_RECEIVED", trace_id=OTHER_TRACE)

    rows = exported(admin, tmp_path / "audit_trace.jsonl")

    assert [(row["trace_id"], row["stage"]) for row in rows] == [
        (TRACE, "INTENT_RECEIVED"),
        (OTHER_TRACE, "INTENT_RECEIVED"),
        (TRACE, "SKILL_LOADED"),
    ]


def test_an_empty_audit_log_exports_an_empty_file(admin, tmp_path):
    assert exported(admin, tmp_path / "audit_trace.jsonl") == []


def test_text_from_a_listener_stays_in_one_line_and_without_keys(admin, tmp_path):
    key = "gsk_" + "a1B2" * 12
    record(admin, "2026-12-21T15:00:00Z", "INTENT_RECEIVED", detail={"human_intent": f"agregá\nesto {key}"})

    path = tmp_path / "audit_trace.jsonl"

    raw = export_audit_trace(PsqlStandIn(admin), Output(), path)

    [line] = path.read_text(encoding="utf-8").splitlines()
    assert json.loads(line)["detail"] == {"human_intent": f"agregá\nesto {HIDDEN}"}
    # Quien la llama puede buscar claves en lo que había antes de ocultarlas.
    assert exposed_keys_in(raw, source=path.name, secrets=[]) == ["audit_trace.jsonl:1 (una clave de Groq)"]

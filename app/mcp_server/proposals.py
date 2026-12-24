"""Las Propuestas: el MCP es el único que las crea y las resuelve (docs/contratos/aprobacion-y-patch.md §6 y §7).

Cada función trabaja en la transacción de quien llama. Si rechaza el pedido, no queda nada escrito.
"""

from dataclasses import dataclass
from typing import Any, Literal

from fastmcp.exceptions import ToolError
from jsonpatch import JsonPointer, make_patch
from psycopg import AsyncConnection
from psycopg.rows import DictRow
from psycopg.types.json import Jsonb

from app.catalog import ARTIST
from app.contracts.audit import AuditEvent, AuditStage
from app.contracts.proposals import (
    PENDING,
    CancelledProposal,
    CommittedProposal,
    Diff,
    DiffAlbum,
    OperationType,
    Proposal,
    ProposalRequest,
    RejectionReason,
)
from app.library import read_library
from app.mcp_server.audit import record_event

Connection = AsyncConnection[DictRow]


def rejection(reason: RejectionReason) -> ToolError:
    """FastAPI reconoce el motivo por el texto y responde el error del contrato."""
    return ToolError(reason)


async def propose_adding(connection: Connection, request: ProposalRequest) -> Proposal:
    before = await library_document(connection, request.listener_id)
    if not before["library"].keys().isdisjoint(request.album_ids):
        raise rejection("patch_conflict")

    albums = await connection.execute(
        f"SELECT id, title, {ARTIST} AS artist FROM albums WHERE id = ANY(%s)", [request.album_ids]
    )
    found = {row["id"]: DiffAlbum(**row) for row in await albums.fetchall()}
    if missing := set(request.album_ids) - found.keys():
        raise ToolError(f"No están en el Catálogo semilla: {', '.join(sorted(missing))}")

    # `added_at` se conoce recién al aprobar.
    added = {
        album_id: {**found[album_id].model_dump(), "added_at": None, "proposal_id": request.proposal_id}
        for album_id in request.album_ids
    }
    return await save_proposal(connection, "add_to_library", request, before, {"library": before["library"] | added})


async def propose_removing(connection: Connection, request: ProposalRequest) -> Proposal:
    before = await library_document(connection, request.listener_id)
    if not set(request.album_ids) <= before["library"].keys():
        raise rejection("patch_conflict")

    kept = {album_id: album for album_id, album in before["library"].items() if album_id not in request.album_ids}
    return await save_proposal(connection, "remove_from_library", request, before, {"library": kept})


async def library_document(connection: Connection, listener_id: str) -> dict[str, Any]:
    """El documento de `GET /api/library`: la base del JSON Patch."""
    return (await read_library(connection, listener_id)).model_dump(mode="json")


async def save_proposal(
    connection: Connection,
    operation_type: OperationType,
    request: ProposalRequest,
    before: dict[str, Any],
    after: dict[str, Any],
) -> Proposal:
    """Guarda el paso de un documento al otro. Es la única vez que se calcula el JSON Patch."""
    current, proposed = before["library"], after["library"]
    proposal = Proposal(
        proposal_id=request.proposal_id,
        human_summary=request.human_summary,
        diffs=[
            Diff(
                id=album_id,
                current_value=album_id in current,
                proposed_value=album_id in proposed,
                album=DiffAlbum(**(current | proposed)[album_id]),
            )
            for album_id in request.album_ids
        ],
        # `make_patch` no garantiza el orden de las operaciones: así, el mismo cambio da siempre el mismo patch.
        json_patch=sorted(make_patch(before, after), key=lambda operation: operation["path"]),
    )
    await connection.execute(
        """
        INSERT INTO proposals (id, listener_id, operation_type, proposed_payload, current_value, proposed_value,
                               json_patch, human_summary, trace_id, skill, skill_version, selected_ids)
        VALUES (%(id)s, %(listener_id)s, %(operation_type)s, %(proposed_payload)s, %(current_value)s,
                %(proposed_value)s, %(json_patch)s, %(human_summary)s, %(trace_id)s, %(skill)s, %(skill_version)s,
                %(selected_ids)s)
        """,
        {
            "id": request.proposal_id,
            "listener_id": request.listener_id,
            "operation_type": operation_type,
            "proposed_payload": Jsonb(request.album_ids),
            "current_value": Jsonb(list(current)),
            "proposed_value": Jsonb(list(proposed)),
            "json_patch": Jsonb(proposal.json_patch),
            "human_summary": request.human_summary,
            "trace_id": request.trace_id,
            "skill": operation_type,
            "skill_version": request.skill_version,
            "selected_ids": request.selected_ids,
        },
    )
    event = AuditEvent(
        trace_id=request.trace_id,
        stage="HITL_PROPOSAL_CREATED",
        listener_id=request.listener_id,
        skill=operation_type,
        mcp_tool=f"propose_{operation_type}",
        proposal_id=request.proposal_id,
        detail=change_detail(request.selected_ids, proposal.json_patch, request.skill_version),
    )
    await record_event(connection, event)
    return proposal


def change_detail(selected_ids: list[str], json_patch: list[dict[str, Any]], skill_version: str) -> dict[str, Any]:
    """El `detail` de los dos eventos que registran un cambio: el propuesto y el aplicado."""
    return {"selected_ids": selected_ids, "json_patch": json_patch, "skill_version": skill_version}


async def lock_pending_proposal(connection: Connection, proposal_id: str, reviewed_by: str) -> DictRow:
    """La Propuesta que `reviewed_by` puede resolver. Queda bloqueada: otra decisión simultánea espera a esta."""
    found = await connection.execute("SELECT * FROM proposals WHERE id = %s FOR UPDATE", [proposal_id])
    proposal = await found.fetchone()
    if proposal is None:
        raise rejection("unknown_proposal")
    if proposal["listener_id"] != reviewed_by:
        raise rejection("forbidden_listener")
    if proposal["status"] != PENDING:
        raise rejection("proposal_already_resolved")
    return proposal


@dataclass(frozen=True)
class LibraryWrite:
    """Cómo se aplica una Propuesta aprobada, según su `operation_type`."""

    # La única operación que puede traer su JSON Patch.
    patch_operation: Literal["add", "remove"]
    # Escribe solo los álbumes que se pueden cambiar. Si son menos que los del patch, no se aplica ninguno.
    statement: str


LIBRARY_WRITES: dict[OperationType, LibraryWrite] = {
    "add_to_library": LibraryWrite(
        patch_operation="add",
        # Con otra alta simultánea del mismo álbum, espera a que termine y no escribe nada.
        statement="""
        INSERT INTO personal_library (listener_id, album_id, proposal_id)
        SELECT %(listener_id)s, unnest(%(album_ids)s::text[]), %(proposal_id)s
        ON CONFLICT DO NOTHING
        """,
    ),
    "remove_from_library": LibraryWrite(
        patch_operation="remove",
        # Con otra baja simultánea del mismo álbum, espera a que termine y no borra nada.
        statement="""
        DELETE FROM personal_library
        WHERE listener_id = %(listener_id)s AND album_id = ANY(%(album_ids)s)
        """,
    ),
}


async def confirm(
    connection: Connection, operation_type: OperationType, proposal_id: str, reviewed_by: str
) -> CommittedProposal:
    """Aplica una Propuesta aprobada: el paso por `APPROVED`, el cambio en la Biblioteca personal y `COMMITTED`."""
    proposal = await lock_pending_proposal(connection, proposal_id, reviewed_by)
    if proposal["operation_type"] != operation_type:
        raise ToolError(f"{proposal_id} no es una Propuesta de {operation_type}")
    write = LIBRARY_WRITES[operation_type]
    album_ids = patched_albums(proposal, write.patch_operation)

    async def record(stage: AuditStage, detail: dict[str, Any]) -> None:
        event = AuditEvent(
            trace_id=proposal["trace_id"],
            stage=stage,
            listener_id=proposal["listener_id"],
            skill=proposal["skill"],
            mcp_tool=f"confirm_{operation_type}",
            proposal_id=proposal_id,
            reviewed_by=reviewed_by,
            detail=detail,
        )
        await record_event(connection, event)

    await connection.execute(
        "UPDATE proposals SET status = 'APPROVED', reviewed_by = %s WHERE id = %s", [reviewed_by, proposal_id]
    )
    await record("HITL_APPROVED", {})

    written = await connection.execute(
        write.statement,
        {"listener_id": proposal["listener_id"], "album_ids": album_ids, "proposal_id": proposal_id},
    )
    if written.rowcount != len(album_ids):
        raise rejection("patch_conflict")

    json_patch = with_added_at(proposal["json_patch"], await library_document(connection, proposal["listener_id"]))
    await connection.execute(
        "UPDATE proposals SET status = 'COMMITTED', resolved_at = now() WHERE id = %s", [proposal_id]
    )
    detail = change_detail(proposal["selected_ids"], json_patch, proposal["skill_version"])
    await record("MCP_TOOL_COMMITTED", detail)
    return CommittedProposal(proposal_id=proposal_id, trace_id=str(proposal["trace_id"]), json_patch=json_patch)


def patched_albums(proposal: DictRow, patch_operation: str) -> list[str]:
    """Los álbumes que toca el JSON Patch guardado. Lo rechaza si hace algo más que lo que el Oyente seleccionó."""
    album_ids = []
    for operation in proposal["json_patch"]:
        match JsonPointer(operation["path"]).parts:
            case ["library", album_id] if (
                operation["op"] == patch_operation and album_id in proposal["selected_ids"]
            ):
                album_ids.append(album_id)
            case _:
                raise rejection("patch_conflict")
    return album_ids


def with_added_at(json_patch: list[dict[str, Any]], after: dict[str, Any]) -> list[dict[str, Any]]:
    """El mismo patch, con la fecha de alta tal como la muestra `GET /api/library`. Una baja no lleva `value`."""
    dated = []
    for operation in json_patch:
        if "value" in operation:
            _, album_id = JsonPointer(operation["path"]).parts
            added_at = after["library"][album_id]["added_at"]
            operation = {**operation, "value": {**operation["value"], "added_at": added_at}}
        dated.append(operation)
    return dated


async def cancel(connection: Connection, proposal_id: str, reviewed_by: str) -> CancelledProposal:
    """Sirve para cualquier `operation_type`: cancelar nunca toca la Biblioteca personal."""
    proposal = await lock_pending_proposal(connection, proposal_id, reviewed_by)
    await connection.execute(
        "UPDATE proposals SET status = 'CANCELLED_BY_HUMAN', resolved_at = now(), reviewed_by = %s WHERE id = %s",
        [reviewed_by, proposal_id],
    )
    event = AuditEvent(
        trace_id=proposal["trace_id"],
        stage="HITL_CANCELLED",
        listener_id=proposal["listener_id"],
        skill=proposal["skill"],
        mcp_tool="cancel_proposal",
        proposal_id=proposal_id,
        reviewed_by=reviewed_by,
    )
    await record_event(connection, event)
    return CancelledProposal(proposal_id=proposal_id, trace_id=str(proposal["trace_id"]))

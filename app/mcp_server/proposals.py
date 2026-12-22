"""Las Propuestas: el MCP es el único que las crea y las resuelve (docs/contratos.md §6 y §7).

Cada función trabaja en la transacción de quien llama. Si rechaza el pedido, no queda nada escrito.
"""

from typing import Any

from fastmcp.exceptions import ToolError
from jsonpatch import make_patch
from psycopg import AsyncConnection
from psycopg.rows import DictRow
from psycopg.types.json import Jsonb

from app.catalog import ARTIST
from app.contracts.audit import AuditEvent
from app.contracts.proposals import (
    CancelledProposal,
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
        detail={
            "selected_ids": request.selected_ids,
            "json_patch": proposal.json_patch,
            "skill_version": request.skill_version,
        },
    )
    await record_event(connection, event)
    return proposal


async def lock_pending_proposal(connection: Connection, proposal_id: str, reviewed_by: str) -> DictRow:
    """La Propuesta que `reviewed_by` puede resolver. Queda bloqueada: otra decisión simultánea espera a esta."""
    found = await connection.execute("SELECT * FROM proposals WHERE id = %s FOR UPDATE", [proposal_id])
    proposal = await found.fetchone()
    if proposal is None:
        raise rejection("unknown_proposal")
    if proposal["listener_id"] != reviewed_by:
        raise rejection("forbidden_listener")
    if proposal["status"] != "AWAITING_HUMAN_APPROVAL":
        raise rejection("proposal_already_resolved")
    return proposal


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

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ResourceError
from pydantic import UUID4, Field, TypeAdapter
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.catalog import read_album
from app.contracts.audit import AuditEvent, AuditStage, ProposalId
from app.contracts.health import Health
from app.contracts.proposals import CancelledProposal, CommittedProposal, Proposal, ProposalRequest
from app.database import Pool, create_pool
from app.library import read_library
from app.mcp_server.audit import record_event
from app.mcp_server.candidates import read_candidates
from app.mcp_server.guard import SwitchedOffGuard
from app.mcp_server.proposals import cancel, confirm, propose_adding, propose_removing

# Solo la lee este proceso. Un valor que no sea booleano impide arrancar.
MCP_ENABLED = TypeAdapter(bool).validate_python(os.environ.get("MCP_ENABLED", "true"))


@asynccontextmanager
async def lifespan(server: FastMCP) -> AsyncIterator[dict[str, Pool]]:
    async with create_pool(os.environ["DATABASE_URL_MCP"]) as pool:
        yield {"pool": pool}


mcp = FastMCP("blue-journey", lifespan=lifespan, strict_input_validation=True)
if not MCP_ENABLED:
    mcp.add_middleware(SwitchedOffGuard())


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    if not MCP_ENABLED:
        return JSONResponse(Health(status="disabled").model_dump(), status_code=503)
    return JSONResponse(Health().model_dump())


# ---------- Resources: solo lectura ----------


@mcp.resource("bluejourney://album/{album_id}", mime_type="application/json")
async def album(context: Context, album_id: str) -> dict[str, Any]:
    """La ficha documental de un álbum del Catálogo semilla."""
    async with context.lifespan_context["pool"].connection() as connection:
        record = await read_album(connection, album_id)
    if record is None:
        raise ResourceError(f"El álbum {album_id} no está en el Catálogo semilla")
    return record.model_dump(mode="json")


@mcp.resource("bluejourney://album/{album_id}/candidates", mime_type="application/json")
async def album_candidates(context: Context, album_id: str) -> list[dict[str, Any]]:
    """Los álbumes conectados con uno, a 1 o 2 saltos: una fila por camino. No conoce al Oyente ni corta la lista."""
    async with context.lifespan_context["pool"].connection() as connection:
        paths = await read_candidates(connection, album_id)
    return [path.model_dump(mode="json") for path in paths]


@mcp.resource("bluejourney://library/{listener_id}", mime_type="application/json")
async def library(context: Context, listener_id: str) -> dict[str, Any]:
    """La Biblioteca personal de un Oyente: el mismo documento de `GET /api/library`."""
    async with context.lifespan_context["pool"].connection() as connection:
        return (await read_library(connection, listener_id)).model_dump(mode="json")


# ---------- Tools ----------


@mcp.tool
async def log_event(
    context: Context,
    trace_id: UUID4,
    stage: AuditStage,
    listener_id: str | None = None,
    skill: str | None = None,
    mcp_tool: str | None = None,
    proposal_id: ProposalId | None = None,
    reviewed_by: str | None = None,
    detail: dict[str, Any] = Field(default_factory=dict),
) -> None:
    """Registra una etapa en la auditoría. Es infraestructura de FastAPI: ninguna skill la ofrece al agente."""
    event = AuditEvent(
        trace_id=trace_id,
        stage=stage,
        listener_id=listener_id,
        skill=skill,
        mcp_tool=mcp_tool,
        proposal_id=proposal_id,
        reviewed_by=reviewed_by,
        detail=detail,
    )
    async with context.lifespan_context["pool"].connection() as connection:
        await record_event(connection, event)


@mcp.tool
async def propose_add_to_library(context: Context, request: ProposalRequest) -> Proposal:
    """Guarda una Propuesta de alta, pendiente de que el Oyente la apruebe. No toca la Biblioteca personal."""
    async with context.lifespan_context["pool"].connection() as connection:
        return await propose_adding(connection, request)


@mcp.tool
async def confirm_add_to_library(context: Context, proposal_id: ProposalId, reviewed_by: str) -> CommittedProposal:
    """Agrega a la Biblioteca personal los álbumes de una Propuesta de alta que el Oyente aprobó. Todo o nada."""
    async with context.lifespan_context["pool"].connection() as connection:
        return await confirm(connection, "add_to_library", proposal_id, reviewed_by)


@mcp.tool
async def propose_remove_from_library(context: Context, request: ProposalRequest) -> Proposal:
    """Guarda una Propuesta de baja, pendiente de que el Oyente la apruebe. No toca la Biblioteca personal."""
    async with context.lifespan_context["pool"].connection() as connection:
        return await propose_removing(connection, request)


@mcp.tool
async def confirm_remove_from_library(
    context: Context, proposal_id: ProposalId, reviewed_by: str
) -> CommittedProposal:
    """Quita de la Biblioteca personal los álbumes de una Propuesta de baja que el Oyente aprobó. Todo o nada."""
    async with context.lifespan_context["pool"].connection() as connection:
        return await confirm(connection, "remove_from_library", proposal_id, reviewed_by)


@mcp.tool
async def cancel_proposal(context: Context, proposal_id: ProposalId, reviewed_by: str) -> CancelledProposal:
    """Descarta una Propuesta pendiente, de alta o de baja. No toca la Biblioteca personal."""
    async with context.lifespan_context["pool"].connection() as connection:
        return await cancel(connection, proposal_id, reviewed_by)

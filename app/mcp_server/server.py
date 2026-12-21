import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastmcp import Context, FastMCP
from pydantic import UUID4, TypeAdapter
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.contracts.audit import AuditEvent, AuditStage, ProposalId
from app.contracts.health import Health
from app.database import Pool, create_pool
from app.mcp_server.audit import record_event
from app.mcp_server.guard import SwitchedOffGuard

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
    detail: dict[str, Any] = {},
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

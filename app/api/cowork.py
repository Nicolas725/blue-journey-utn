"""La vuelta de Co-Work y la decisión del Oyente sobre una Propuesta.

Orden de los chequeos de un pedido: MCP encendido, Oyente, álbumes y router.
"""

import asyncio
import json
import logging
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.exception_handlers import http_exception_handler

from app.agent.hard_stops import hard_stops
from app.agent.library_change import ProposalRejected
from app.agent.state import Decision
from app.api.current_listener import find_listener
from app.api.errors import api_error
from app.api.mcp import McpAnswerLost, McpDisabled, is_mcp_enabled
from app.api.skill_flows import resume_with_decision, run_skill_flow
from app.api.turn import Turn
from app.contracts.cowork import IntentRequest, IntentResponse, NoSkillResponse
from app.contracts.errors import MCP_DISABLED_MESSAGE
from app.contracts.listeners import ListenerProfile
from app.contracts.proposals import PENDING, ApprovalRequest, ApprovalResponse, RejectionReason
from app.database import Pool

logger = logging.getLogger(__name__)

NO_SKILL_MESSAGES = {
    "none": (
        "No entendí qué querés hacer con tu selección. Probá con «recomendame…», «agregá…» o «quitá…». "
        "Se agrega desde el Catálogo, la ficha o Recomendaciones, y se quita desde Mi Biblioteca o la ficha."
    ),
    "ambiguous": "No me queda claro qué querés hacer. Probá con «recomendame…», «agregá…» o «quitá…».",
}

REJECTIONS: dict[RejectionReason, tuple[int, str]] = {
    "unknown_proposal": (404, "No encontramos esa Propuesta. Volvé a pedirle el cambio al agente."),
    "forbidden_listener": (403, "Esa Propuesta es de otro Oyente: solo su dueño puede aprobarla o cancelarla."),
    "proposal_already_resolved": (
        409,
        "Esa Propuesta ya estaba resuelta: no se cambió nada más. En Mi Biblioteca ves cómo quedó.",
    ),
    "patch_conflict": (
        409,
        "Tu Biblioteca personal cambió y esta Propuesta ya no se puede aplicar. Volvé a pedirle el cambio al agente.",
    ),
}


async def start_trace(request: Request) -> str:
    # También en `request.state`: de ahí la toma el `503` si el MCP falta en cualquier punto de la vuelta.
    request.state.trace_id = str(uuid.uuid4())
    return request.state.trace_id


async def require_mcp() -> None:
    if not await is_mcp_enabled():
        raise McpDisabled


async def get_pool(request: Request) -> Pool:
    return request.app.state.pool


async def require_turn_listener(
    pool: Annotated[Pool, Depends(get_pool)], x_listener_id: Annotated[str | None, Header()] = None
) -> ListenerProfile:
    """Como `CurrentListener`, pero devuelve la conexión enseguida: una vuelta puede esperar al LLM hasta 60 s."""
    async with pool.connection() as database:
        return await find_listener(database, x_listener_id)


# FastAPI resuelve estas dependencias en orden, antes que las del endpoint.
router = APIRouter(prefix="/cowork", dependencies=[Depends(start_trace), Depends(require_mcp)])


@router.post("/intent")
async def receive_intent(
    request: Request,
    pool: Annotated[Pool, Depends(get_pool)],
    trace_id: Annotated[str, Depends(start_trace)],
    listener: Annotated[ListenerProfile, Depends(require_turn_listener)],
    intent: IntentRequest,
) -> IntentResponse:
    seconds = hard_stops().turn_timeout_seconds
    turn = Turn(trace_id, listener, intent, time_limit=asyncio.timeout(seconds))
    try:
        async with turn.time_limit:
            return await answer_intent(request, pool, turn)
    except TimeoutError:
        await turn.record("HARD_STOP", detail={"limit": "TURN_TIMEOUT_SECONDS", "seconds": seconds})
        message = "El agente tardó demasiado y cortó la vuelta sin cambiar nada. Probá de nuevo."
        raise api_error(503, "time_limit", message, trace_id) from None


async def answer_intent(request: Request, pool: Pool, turn: Turn) -> IntentResponse:
    intent = turn.intent
    await turn.record("INTENT_RECEIVED", detail=intent.model_dump())
    await require_known_albums(pool, turn)

    skills = request.app.state.skill_router
    matches = skills.matches(intent.current_view, intent.human_intent)
    if len(matches) != 1:
        cause = "ambiguous" if matches else "none"
        await turn.record("ROUTER_NO_SKILL", detail={"cause": cause})
        return NoSkillResponse(trace_id=turn.trace_id, cause=cause, message=NO_SKILL_MESSAGES[cause])

    [skill] = matches
    loaded = skills.load(skill)
    await turn.record("SKILL_LOADED", skill=skill.name, detail={"skill_version": skill.version})
    return await run_skill_flow(request.app.state.agent, turn, loaded)


async def require_known_albums(pool: Pool, turn: Turn) -> None:
    selected = set(turn.intent.selected_ids)
    async with pool.connection() as database:
        known = await database.execute("SELECT id FROM albums WHERE id = ANY(%s)", [list(selected)])
        if known.rowcount < len(selected):
            message = "Alguno de los álbumes que seleccionaste no está en el Catálogo semilla."
            raise api_error(404, "unknown_album", message, turn.trace_id)


@router.post("/approve")
async def receive_decision(
    request: Request,
    pool: Annotated[Pool, Depends(get_pool)],
    listener: Annotated[ListenerProfile, Depends(require_turn_listener)],
    approval: ApprovalRequest,
) -> ApprovalResponse:
    async with pool.connection() as database:
        found = await database.execute(
            "SELECT listener_id, operation_type, status, skill, trace_id::text FROM proposals WHERE id = %s",
            [approval.proposal_id],
        )
        proposal = await found.fetchone()
    if proposal is None:
        raise ProposalRejected("unknown_proposal")
    # La decisión sigue la traza de la Propuesta, también si termina en un error.
    request.state.trace_id = proposal["trace_id"]
    if not approval.reviewed_by == listener.id == proposal["listener_id"]:
        raise ProposalRejected("forbidden_listener")
    if proposal["status"] != PENDING:
        raise ProposalRejected("proposal_already_resolved")

    decision = Decision(
        skill=request.app.state.skill_router.find(proposal["skill"]),
        proposal_id=approval.proposal_id,
        operation_type=proposal["operation_type"],
        approved=approval.approved,
        reviewed_by=approval.reviewed_by,
    )
    return await resume_with_decision(request.app.state.agent, decision)


async def answer_rejection(request: Request, error: ProposalRejected) -> Response:
    """Única salida de `ProposalRejected`, la decida la API o una Tool del MCP."""
    status, message = REJECTIONS[error.reason]
    return await http_exception_handler(request, api_error(status, error.reason, message, request.state.trace_id))


async def answer_mcp_disabled(request: Request, error: McpDisabled) -> Response:
    """Única salida de `McpDisabled`, venga del chequeo inicial o de una llamada en medio de la vuelta."""
    trace_id = request.state.trace_id
    event = {"stage": "MCP_DISABLED", "trace_id": trace_id, "path": request.url.path}
    logger.warning("%s", json.dumps(event), exc_info=error.__cause__)
    message = MCP_DISABLED_MESSAGE
    if isinstance(error, McpAnswerLost) and request.url.path.endswith("/approve"):
        # Pudo guardarse. No se afirma ninguna de las dos cosas: al volver a decidir, la Tool dice cómo quedó.
        message = (
            "El agente dejó de contestar y no sabemos si tu decisión llegó a aplicarse. "
            "Probá de nuevo: si ya se había aplicado, no se repite y vas a ver tu Biblioteca personal al día."
        )
    return await http_exception_handler(request, api_error(503, "mcp_disabled", message, trace_id))

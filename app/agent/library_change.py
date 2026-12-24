"""Los nodos de las skills que cambian la Biblioteca personal: preparan la Propuesta, esperan al Oyente y la resuelven.

Sirven para toda skill de `LIBRARY_OPERATIONS`. La Tool que se llama sale del nombre de la skill o del
`operation_type` de la Propuesta, y tiene que estar en los `allowed_mcp_tools` de esa skill.
"""

import asyncio
from dataclasses import dataclass
from typing import Any, cast, get_args

from fastmcp.exceptions import ToolError
from langgraph.runtime import Runtime
from langgraph.types import interrupt

from app.agent.state import AgentRuntime, AgentState, Decision
from app.api.mcp import call_tool, read_albums, read_resource
from app.api.skills import Skill
from app.contracts.cowork import AbstentionReason
from app.contracts.proposals import ProposalCard, RejectionReason


@dataclass(frozen=True)
class LibraryOperation:
    # Sobre qué álbumes se puede hacer: los que ya están en la Biblioteca personal, o los que faltan.
    on_albums_in_library: bool
    # La Abstención cuando ninguno de los seleccionados sirve.
    nothing_to_do: AbstentionReason


# Por nombre de skill, que es también el `operation_type` de sus Propuestas.
LIBRARY_OPERATIONS = {
    "add_to_library": LibraryOperation(on_albums_in_library=False, nothing_to_do="already_in_library"),
    "remove_from_library": LibraryOperation(on_albums_in_library=True, nothing_to_do="not_in_library"),
}


class ToolNotAllowed(Exception):
    """La skill no declara esa Tool en `allowed_mcp_tools`: es un error de su `SKILL.md`, no del pedido."""


class ProposalRejected(Exception):
    """La Propuesta no se pudo crear o resolver. `app.api.cowork` la convierte en el error del contrato."""

    def __init__(self, reason: RejectionReason) -> None:
        super().__init__(reason)
        self.reason = reason


async def call_skill_tool(skill: Skill, name: str, arguments: dict[str, Any]) -> Any:
    """La única puerta del agente a las Tools que modifican datos."""
    if name not in skill.allowed_mcp_tools:
        raise ToolNotAllowed(f"{skill.name} no puede llamar a {name}")
    try:
        return await call_tool(name, arguments)
    except ToolError as error:
        if (reason := str(error)) in get_args(RejectionReason):
            raise ProposalRejected(cast(RejectionReason, reason)) from None
        raise


async def gather_library(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """Lee los álbumes y la Biblioteca personal por MCP Resources. Si no hay nada que cambiar, no llama al modelo."""
    turn = runtime.context.turn
    operation = LIBRARY_OPERATIONS[runtime.context.loaded.skill.name]
    selected_ids = turn.intent.selected_ids
    library, albums = await asyncio.gather(
        read_resource(f"bluejourney://library/{turn.listener_id}"), read_albums(selected_ids)
    )
    valid_ids = [
        album_id for album_id in selected_ids if (album_id in library["library"]) == operation.on_albums_in_library
    ]
    if not valid_ids:
        return {"abstention": operation.nothing_to_do}
    return {
        "model_context": {
            "selected_albums": albums,
            "library": library["library"],
            "human_intent": turn.intent.human_intent,
        },
        "valid_ids": valid_ids,
        "max_ids": len(valid_ids),
    }


async def propose_change(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """Guarda la Propuesta con lo que eligió el modelo. El diff y el JSON Patch los calcula la Tool."""
    turn, skill = runtime.context.turn, runtime.context.loaded.skill
    output = state["output"]
    # Desde acá la vuelta no se corta: el Oyente no puede recibir `time_limit` por una Propuesta que se guardó.
    turn.settle()
    request = {
        "proposal_id": runtime.context.proposal_id,
        "trace_id": turn.trace_id,
        "listener_id": turn.listener_id,
        "skill_version": skill.version,
        "selected_ids": turn.intent.selected_ids,
        "album_ids": output["album_ids"],
        "human_summary": output["human_summary"],
    }
    return {"proposal": await call_skill_tool(skill, f"propose_{skill.name}", {"request": request})}


async def human_gate(state: AgentState) -> None:
    """El freno: el grafo no sigue hasta que el Oyente decide.

    Al reanudar, LangGraph ejecuta el nodo entero otra vez. Por eso no hace nada más que esperar.
    """
    interrupt(ProposalCard(proposal=state["proposal"]).model_dump())


async def resolve_proposal(state: AgentState, runtime: Runtime[Decision]) -> AgentState:
    """Aplica la decisión del pedido actual, que viene en el contexto.

    No sale del estado: si la Tool falla, el freno ya quedó atrás, y el Oyente puede volver con otra decisión.
    """
    runtime.context.resolution = await apply_decision(runtime.context)
    return {"resolution": runtime.context.resolution}


async def apply_decision(decision: Decision) -> dict[str, Any]:
    tool = f"confirm_{decision.operation_type}" if decision.approved else "cancel_proposal"
    arguments = {"proposal_id": decision.proposal_id, "reviewed_by": decision.reviewed_by}
    return await call_skill_tool(decision.skill, tool, arguments)

"""El punto donde la API le pasa el control al grafo del agente, y donde lo reanuda con la decisión del Oyente."""

import secrets
from typing import Any

from langgraph.types import Command
from pydantic import TypeAdapter

from app.agent.graph import OUTPUT_MODELS, Agent, AgentContext
from app.agent.library_change import LIBRARY_OPERATIONS, apply_decision, human_gate, resolve_proposal
from app.agent.llm import LlmUnavailable
from app.agent.state import Decision
from app.api.errors import api_error
from app.api.skills import LoadedSkill
from app.api.turn import Turn
from app.contracts.cowork import IntentResponse
from app.contracts.proposals import ApprovalResponse

RESPONSE = TypeAdapter(IntentResponse)
RESOLUTION = TypeAdapter(ApprovalResponse)


async def run_skill_flow(agent: Agent, turn: Turn, loaded: LoadedSkill) -> IntentResponse:
    """Resuelve la vuelta con la skill ya cargada y auditada. Cada ticket reemplaza el `501` de la suya."""
    skill = loaded.skill
    if skill.output_model not in OUTPUT_MODELS:
        message = "Entendí tu pedido, pero todavía no aprendí a resolverlo."
        raise api_error(501, "skill_not_implemented", message, turn.trace_id)

    proposal_id = f"HITL-{secrets.token_hex(4).upper()}"
    # Una Recomendación no se reanuda: le alcanza la traza como hilo. El de una Propuesta es su `proposal_id`.
    thread_id = proposal_id if skill.name in LIBRARY_OPERATIONS else turn.trace_id
    try:
        result = await agent.ainvoke(
            {}, thread(thread_id), context=AgentContext(turn, loaded, proposal_id), version="v2"
        )
    except LlmUnavailable:
        message = "El agente no pudo consultar al modelo de lenguaje. Probá de nuevo en un rato."
        raise api_error(503, "llm_unavailable", message, turn.trace_id) from None
    if result.interrupts:
        [pause] = result.interrupts
        card = {"response_type": "proposal", "trace_id": turn.trace_id, "skill": skill.name, **pause.value}
        return RESPONSE.validate_python(card)
    return RESPONSE.validate_python(result.value["response"])


async def resume_with_decision(agent: Agent, decision: Decision) -> ApprovalResponse:
    """Reanuda el grafo donde quedó esperando al Oyente.

    La fuente de verdad es `proposals`, no el checkpoint: si el hilo no está o quedó en otro punto, la decisión se
    aplica igual, con la misma Tool. Si dos decisiones llegan juntas, el MCP deja pasar una sola.
    """
    config = thread(decision.proposal_id)
    waiting = (await agent.aget_state(config)).next
    # `resolve_proposal` es un intento anterior que no llegó a terminar, por ejemplo porque se cayó el MCP.
    if waiting in [(human_gate.__name__,), (resolve_proposal.__name__,)]:
        answer = {"approved": decision.approved, "reviewed_by": decision.reviewed_by}
        await agent.ainvoke(Command(resume=answer), config, context=decision, version="v2")
    # Si otra decisión terminó el hilo justo antes, reanudarlo no ejecuta nada: la Tool todavía no opinó sobre esta.
    if decision.resolution is None:
        decision.resolution = await apply_decision(decision)
    return RESOLUTION.validate_python(decision.resolution)


def thread(thread_id: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": thread_id}}

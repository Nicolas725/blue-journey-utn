"""El punto donde la vuelta pasa de la skill elegida al grafo del agente."""

from pydantic import TypeAdapter

from app.agent.graph import Agent, AgentContext
from app.agent.llm import LlmUnavailable
from app.api.errors import api_error
from app.api.skills import LoadedSkill
from app.api.turn import Turn
from app.contracts.cowork import IntentResponse

RESPONSE = TypeAdapter(IntentResponse)


async def run_skill_flow(agent: Agent, turn: Turn, loaded: LoadedSkill) -> IntentResponse:
    """Resuelve la vuelta con la skill ya cargada y auditada. Cada ticket reemplaza el `501` de la suya."""
    if loaded.skill.name != "recommend_albums":
        message = "Entendí tu pedido, pero todavía no aprendí a resolverlo."
        raise api_error(501, "skill_not_implemented", message, turn.trace_id)

    # Una Recomendación no se reanuda: le alcanza la traza como hilo. El de una Propuesta es su `proposal_id`.
    config = {"configurable": {"thread_id": turn.trace_id}}
    try:
        state = await agent.ainvoke({}, config, context=AgentContext(turn, loaded))
    except LlmUnavailable:
        message = "El agente no pudo consultar al modelo de lenguaje. Probá de nuevo en un rato."
        raise api_error(503, "llm_unavailable", message, turn.trace_id) from None
    return RESPONSE.validate_python(state["response"])

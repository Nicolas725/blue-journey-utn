"""El grafo del agente: uno solo para todas las skills, con sus checkpoints en el schema `langgraph`.

El código arma el contexto, comprueba la salida y adjunta la evidencia. El modelo elige y explica, en una llamada.
"""

import asyncio
import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from functools import partial
from typing import Any, TypedDict

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime
from pydantic import ValidationError

from app.agent.candidates import assemble_candidates, for_the_model
from app.agent.llm import ask_llm
from app.api.mcp import read_resource
from app.api.skills import LoadedSkill
from app.api.turn import Turn
from app.contracts.agent_output import AgentOutput, RecommendOutput
from app.contracts.cowork import AbstentionReason, AbstentionResponse, RecommendationsResponse
from app.contracts.recommendations import CandidatePath, Recommendation
from app.database import create_pool

ABSTENTION_MESSAGES: dict[AbstentionReason, str] = {
    "no_candidates": "No encontré en el Catálogo semilla discos con evidencia que los conecte con tu selección.",
    "validation_failed": "No pude armar una respuesta que se apoye en la evidencia del Catálogo semilla. Probá de nuevo.",
}

OUTPUT_MODELS: dict[str, type[AgentOutput]] = {"RecommendOutput": RecommendOutput}


@dataclass(frozen=True)
class AgentContext:
    """Lo que los nodos usan y no se guarda en los checkpoints. Se pasa en cada invocación, también al reanudar."""

    turn: Turn
    loaded: LoadedSkill


class AgentState(TypedDict, total=False):
    """Lo que se guarda en cada checkpoint: solo datos JSON."""

    # Los candidatos con toda su evidencia. De acá sale la que se adjunta a cada Recomendación.
    candidates: list[dict[str, Any]]
    # Lo que recibe el modelo, además de la skill.
    model_context: dict[str, Any]
    # Lo que contestó el modelo, sin validar.
    raw_output: str
    # La salida del modelo que pasó la comprobación.
    output: dict[str, Any]
    # Si está, la vuelta termina en una Abstención.
    abstention: AbstentionReason
    response: dict[str, Any]


Agent = CompiledStateGraph[AgentState, AgentContext]
AgentRuntime = Runtime[AgentContext]


async def gather_candidates(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """Lee todo por MCP Resources y arma los candidatos. Sin ninguno, el modelo no se llama."""
    turn = runtime.context.turn
    selected_ids = turn.intent.selected_ids
    library, albums, paths = await asyncio.gather(
        read_resource(f"bluejourney://library/{turn.listener_id}"),
        read_albums(selected_ids),
        asyncio.gather(*(read_resource(f"bluejourney://album/{album_id}/candidates") for album_id in selected_ids)),
    )
    candidates = assemble_candidates(
        [CandidatePath(**path) for album_paths in paths for path in album_paths],
        excluded={*selected_ids, *library["library"]},
    )
    if not candidates:
        return {"abstention": "no_candidates"}
    return {
        "candidates": [candidate.model_dump() for candidate in candidates],
        "model_context": {
            "selected_albums": albums,
            "candidates": [for_the_model(candidate) for candidate in candidates],
            "listener_level": turn.listener.level,
            "max_recommendations": turn.intent.constraints.max_recommendations,
            "human_intent": turn.intent.human_intent,
        }
    }


async def ask_model(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """La única llamada al LLM de la vuelta."""
    loaded = runtime.context.loaded
    raw_output = await ask_llm(
        system=loaded.prompt,
        user=json.dumps(state["model_context"], ensure_ascii=False),
        temperature=loaded.skill.temperature,
        output_model=OUTPUT_MODELS[loaded.skill.output_model],
        record=partial(runtime.context.turn.record, skill=loaded.skill.name),
    )
    return {"raw_output": raw_output}


async def check_output(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """Deja pasar solo una salida que se puede entregar tal cual."""
    max_recommendations = runtime.context.turn.intent.constraints.max_recommendations
    try:
        output = RecommendOutput.model_validate_json(state["raw_output"])
    except ValidationError:
        return {"abstention": "validation_failed"}
    picked = [pick.album_id for pick in output.recommendations]
    deliverable = (
        output.abstention is None
        and 1 <= len(picked) <= max_recommendations
        and len(set(picked)) == len(picked)
        and set(picked) <= {candidate["album_id"] for candidate in state["candidates"]}
    )
    return {"output": output.model_dump()} if deliverable else {"abstention": "validation_failed"}


async def deliver_recommendations(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """Completa cada elección del modelo con los datos del Catálogo semilla y su evidencia."""
    turn, skill = runtime.context.turn, runtime.context.loaded.skill
    output = RecommendOutput(**state["output"])
    evidence = {candidate["album_id"]: candidate["evidence"] for candidate in state["candidates"]}
    album_ids = [pick.album_id for pick in output.recommendations]
    response = RecommendationsResponse(
        trace_id=turn.trace_id,
        skill=skill.name,
        recommendations=[
            Recommendation(
                album_id=pick.album_id,
                title=album["title"],
                artist=album["artist"],
                explanation=pick.explanation,
                evidence=evidence[pick.album_id],
            )
            for pick, album in zip(output.recommendations, await read_albums(album_ids), strict=True)
        ],
    )
    await turn.record("RECOMMENDATIONS_DELIVERED", skill=skill.name, detail={"album_ids": album_ids})
    return {"response": response.model_dump()}


async def abstain(state: AgentState, runtime: AgentRuntime) -> AgentState:
    turn, skill = runtime.context.turn, runtime.context.loaded.skill
    reason = state["abstention"]
    response = AbstentionResponse(
        trace_id=turn.trace_id, skill=skill.name, reason=reason, message=ABSTENTION_MESSAGES[reason]
    )
    await turn.record("ABSTENTION", skill=skill.name, detail={"reason": reason})
    return {"response": response.model_dump()}


async def read_albums(album_ids: list[str]) -> list[dict[str, Any]]:
    return await asyncio.gather(*(read_resource(f"bluejourney://album/{album_id}") for album_id in album_ids))


def build_graph() -> StateGraph[AgentState, AgentContext]:
    graph = StateGraph(AgentState, context_schema=AgentContext)
    for node in [gather_candidates, ask_model, check_output, deliver_recommendations, abstain]:
        graph.add_node(node)

    def unless_abstaining(next_node: str) -> Any:
        return lambda state: "abstain" if "abstention" in state else next_node

    graph.add_edge(START, "gather_candidates")
    graph.add_conditional_edges("gather_candidates", unless_abstaining("ask_model"), ["ask_model", "abstain"])
    graph.add_edge("ask_model", "check_output")
    graph.add_conditional_edges(
        "check_output", unless_abstaining("deliver_recommendations"), ["deliver_recommendations", "abstain"]
    )
    graph.add_edge("deliver_recommendations", END)
    graph.add_edge("abstain", END)
    return graph


@asynccontextmanager
async def open_agent(database_url: str) -> AsyncIterator[Agent]:
    """El grafo compilado con `AsyncPostgresSaver`, con su propio pool sobre el schema `langgraph`."""
    # `autocommit` y `prepare_threshold=0` son las opciones con las que el saver abre sus propias conexiones.
    options = {"options": "-csearch_path=langgraph", "autocommit": True, "prepare_threshold": 0}
    async with create_pool(database_url, **options) as pool:
        saver = AsyncPostgresSaver(pool)
        await saver.setup()
        yield build_graph().compile(checkpointer=saver)

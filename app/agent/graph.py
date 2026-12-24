"""El grafo del agente: uno solo para todas las skills, con sus checkpoints en el schema `langgraph`.

El código arma el contexto, valida la salida y adjunta la evidencia. El modelo elige y explica en una llamada, y si
la salida no sirve tiene una sola oportunidad de corregirse.
"""

import asyncio
import json
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from functools import partial
from typing import Any, cast

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agent.candidates import assemble_candidates, for_the_model
from app.agent.catalog_names import catalog_names, is_name_control_enabled
from app.agent.hard_stops import hard_stops
from app.agent.library_change import LIBRARY_OPERATIONS, gather_library, human_gate, propose_change, resolve_proposal
from app.agent.llm import ask_llm
from app.agent.state import AgentContext, AgentRuntime, AgentState
from app.agent.validator import InvalidOutput, quoted, validate_output
from app.api.mcp import read_albums, read_resource
from app.contracts.agent_output import AddToLibraryOutput, AgentOutput, RecommendOutput, RemoveFromLibraryOutput
from app.contracts.cowork import AbstentionReason, AbstentionResponse, RecommendationsResponse
from app.contracts.recommendations import CandidatePath, Recommendation
from app.database import create_pool

ABSTENTION_MESSAGES: dict[AbstentionReason, str] = {
    "no_candidates": "No encontré en el Catálogo semilla discos con evidencia que los conecte con tu selección.",
    "already_in_library": "Los discos que seleccionaste ya están en tu Biblioteca personal.",
    "not_in_library": "Ninguno de los discos que seleccionaste está en tu Biblioteca personal.",
    "validation_failed": (
        "No pude armar una respuesta que se apoye en la evidencia del Catálogo semilla. Probá de nuevo."
    ),
}

# Por el `output_model` de cada `SKILL.md`.
OUTPUT_MODELS: dict[str, type[AgentOutput]] = {
    "RecommendOutput": RecommendOutput,
    "AddToLibraryOutput": AddToLibraryOutput,
    "RemoveFromLibraryOutput": RemoveFromLibraryOutput,
}


Agent = CompiledStateGraph[AgentState, AgentContext]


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
        },
        "valid_ids": [candidate.album_id for candidate in candidates],
        "max_ids": turn.intent.constraints.max_recommendations,
    }


async def ask_model(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """Le pide una respuesta al modelo. En la corrección suma la que se rechazó y por qué."""
    loaded = runtime.context.loaded
    model_context = state["model_context"]
    if "validation_error" in state:
        correction = {"rejected_answer": state["raw_output"], "error": state["validation_error"]}
        model_context = {**model_context, "correction": correction}
    raw_output = await ask_llm(
        system=loaded.prompt,
        user=json.dumps(model_context, ensure_ascii=False),
        temperature=loaded.skill.temperature,
        output_model=OUTPUT_MODELS[loaded.skill.output_model],
        record=partial(runtime.context.turn.record, skill=loaded.skill.name),
    )
    # PostgreSQL no guarda un `\0`, y el estado va a los checkpoints.
    return {"raw_output": raw_output.replace("\0", ""), "attempt": state.get("attempt", 0) + 1}


def unsupported_names(state: AgentState, selected_ids: list[str], output: AgentOutput) -> Iterator[str]:
    """Control de nombres: una explicación solo nombra lo que respaldan sus conexiones o los álbumes en juego."""
    if not isinstance(output, RecommendOutput) or not is_name_control_enabled():
        return
    evidence = {candidate["album_id"]: candidate["evidence"] for candidate in state["candidates"]}
    for index, pick in enumerate(output.recommendations):
        # Un `album_id` inventado ya es un error, y no tiene evidencia con la que comparar.
        if pick.album_id in evidence:
            names = catalog_names().unsupported(
                pick.explanation,
                evidence=naming_details(evidence[pick.album_id]),
                album_ids=[pick.album_id, *selected_ids],
            )
            for name in names:
                yield (
                    f"recommendations.{index}.explanation names {quoted(name)}, "
                    "which the evidence of that album does not support: leave it out"
                )


def naming_details(evidence: list[dict[str, Any]]) -> list[str]:
    """Los `detail` que respaldan un nombre. Un puente no cuenta si su álbum seleccionado ya se conecta directo.

    El que une Kind of Blue con Blue Train pasa por Cannonball Adderley, que no toca en Blue Train: si contara, la
    explicación podría ubicarlo ahí.
    """
    direct = {path["evidence_path"][0] for path in evidence if path["connection_type"] != "bridge_musician"}
    return [
        path["detail"]
        for path in evidence
        if path["connection_type"] != "bridge_musician" or path["evidence_path"][0] not in direct
    ]


async def check_output(state: AgentState, runtime: AgentRuntime) -> AgentState:
    """Deja pasar solo una salida que se puede entregar tal cual, o la Abstención que declaró el modelo."""
    turn, skill = runtime.context.turn, runtime.context.loaded.skill
    try:
        output = validate_output(
            state["raw_output"],
            OUTPUT_MODELS[skill.output_model],
            valid_ids=state["valid_ids"],
            max_ids=state["max_ids"],
            check_content=partial(unsupported_names, state, turn.intent.selected_ids),
        )
    except InvalidOutput as invalid:
        error, attempt = str(invalid), state["attempt"]
        await turn.record("VALIDATION_FAILED", skill=skill.name, detail={"attempt": attempt, "error": error})
        may_correct = attempt < hard_stops().max_llm_calls
        return {"validation_error": error} if may_correct else {"abstention": "validation_failed"}
    checked: AgentState = {"output": output.model_dump()}
    return {**checked, "abstention": "llm_abstained"} if output.abstention else checked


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
    message = state["output"]["abstention"]["reason"] if reason == "llm_abstained" else ABSTENTION_MESSAGES[reason]
    response = AbstentionResponse(trace_id=turn.trace_id, skill=skill.name, reason=reason, message=message)
    await turn.record("ABSTENTION", skill=skill.name, detail={"reason": reason})
    return {"response": response.model_dump()}


def changes_the_library(runtime: AgentRuntime) -> bool:
    return runtime.context.loaded.skill.name in LIBRARY_OPERATIONS


def build_graph() -> StateGraph[AgentState, AgentContext]:
    graph = StateGraph(AgentState, context_schema=AgentContext)
    for node in [
        gather_candidates,
        gather_library,
        ask_model,
        check_output,
        deliver_recommendations,
        abstain,
        propose_change,
    ]:
        graph.add_node(node)
    graph.add_node(human_gate)
    # Al reanudar desde `human_gate`, el contexto es `Decision` en lugar de `AgentContext`.
    graph.add_node(cast(Any, resolve_proposal))

    def choose_gathering(state: AgentState, runtime: AgentRuntime) -> str:
        return "gather_library" if changes_the_library(runtime) else "gather_candidates"

    def after_gathering(state: AgentState) -> str:
        return "abstain" if "abstention" in state else "ask_model"

    def after_checking(state: AgentState, runtime: AgentRuntime) -> str:
        if "abstention" in state:
            return "abstain"
        if "output" not in state:
            return "ask_model"
        return "propose_change" if changes_the_library(runtime) else "deliver_recommendations"

    graph.add_conditional_edges(START, choose_gathering, ["gather_candidates", "gather_library"])
    for gathering in ["gather_candidates", "gather_library"]:
        graph.add_conditional_edges(gathering, after_gathering, ["ask_model", "abstain"])
    graph.add_edge("ask_model", "check_output")
    graph.add_conditional_edges(
        "check_output", after_checking, ["deliver_recommendations", "propose_change", "ask_model", "abstain"]
    )
    graph.add_edge("deliver_recommendations", END)
    graph.add_edge("abstain", END)
    graph.add_edge("propose_change", "human_gate")
    graph.add_edge("human_gate", "resolve_proposal")
    graph.add_edge("resolve_proposal", END)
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

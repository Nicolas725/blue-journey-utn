"""Qué comparten los nodos del grafo: el estado que se guarda y el contexto que no."""

from dataclasses import dataclass
from typing import Any, TypedDict

from langgraph.runtime import Runtime

from app.api.skills import LoadedSkill, Skill
from app.api.turn import Turn
from app.contracts.audit import ProposalId
from app.contracts.cowork import AbstentionReason
from app.contracts.proposals import OperationType


@dataclass(frozen=True)
class AgentContext:
    """Lo que usan los nodos de la vuelta y no se guarda en los checkpoints."""

    turn: Turn
    loaded: LoadedSkill
    # El de la Propuesta, si la vuelta llega a crear una.
    proposal_id: ProposalId


@dataclass
class Decision:
    """Lo que contestó el Oyente. Es el contexto al reanudar, en lugar de `AgentContext`: la vuelta ya terminó."""

    # La skill que creó la Propuesta.
    skill: Skill
    proposal_id: ProposalId
    operation_type: OperationType
    approved: bool
    reviewed_by: str
    # Lo que contestó la Tool a esta decisión. El `resolution` del estado puede ser el de otra que llegó a la par.
    resolution: dict[str, Any] | None = None


class AgentState(TypedDict, total=False):
    """Lo que se guarda en cada checkpoint: solo datos JSON."""

    # Los candidatos con toda su evidencia. De acá sale la que se adjunta a cada Recomendación.
    candidates: list[dict[str, Any]]
    # Lo que recibe el modelo, además de la skill.
    model_context: dict[str, Any]
    # Los álbumes que el modelo puede elegir, y cuántos como máximo. Cada skill pone los suyos.
    valid_ids: list[str]
    max_ids: int
    # Lo que contestó el modelo, sin validar, y cuántas veces contestó en la vuelta.
    raw_output: str
    attempt: int
    # Por qué no sirvió la última respuesta.
    validation_error: str
    # La salida del modelo que pasó la validación.
    output: dict[str, Any]
    # Si está, la vuelta termina en una Abstención.
    abstention: AbstentionReason
    response: dict[str, Any]
    # La Propuesta ya guardada: lo que `human_gate` le muestra al Oyente.
    proposal: dict[str, Any]
    # Cómo terminó la Propuesta.
    resolution: dict[str, Any]


AgentRuntime = Runtime[AgentContext]

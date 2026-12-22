"""Lo que el LLM devuelve en cada skill (docs/contratos.md §5). Nunca incluye evidencia: la agrega el código."""

from pydantic import BaseModel, ConfigDict


class AgentOutput(BaseModel):
    """Base de las salidas. Sin campos opcionales ni extras: es lo que pide el modo estricto de los proveedores."""

    model_config = ConfigDict(extra="forbid")


class Abstention(AgentOutput):
    reason: str


class RecommendationPick(AgentOutput):
    album_id: str
    explanation: str


class RecommendOutput(AgentOutput):
    abstention: Abstention | None
    recommendations: list[RecommendationPick]

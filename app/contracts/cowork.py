from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.contracts.proposals import ProposalCard
from app.contracts.recommendations import Recommendation
from app.contracts.text import StorableText

View = Literal["catalog", "album_detail", "personal_library", "recommendations"]


def without_repeats(ids: list[str]) -> list[str]:
    if len(set(ids)) < len(ids):
        raise ValueError("no puede repetir álbumes")
    return ids


class Constraints(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_recommendations: int = Field(default=5, ge=1, le=5)


class IntentRequest(BaseModel):
    """El pedido del Oyente: `POST /cowork/intent`"""

    model_config = ConfigDict(extra="forbid")

    selected_ids: Annotated[list[StorableText], Field(min_length=1, max_length=5), AfterValidator(without_repeats)]
    current_view: View
    human_intent: Annotated[StorableText, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    constraints: Constraints


class NoSkillResponse(BaseModel):
    """El router no eligió: ninguna skill coincidió, o coincidió más de una."""

    response_type: Literal["no_skill"] = "no_skill"
    trace_id: str
    cause: Literal["none", "ambiguous"]
    message: str


class RecommendationsResponse(BaseModel):
    response_type: Literal["recommendations"] = "recommendations"
    trace_id: str
    skill: str
    recommendations: list[Recommendation]


class ProposalResponse(ProposalCard):
    """Un cambio preparado que espera la decisión del Oyente. Todavía no se aplicó nada."""

    response_type: Literal["proposal"] = "proposal"
    trace_id: str
    skill: str


AbstentionReason = Literal[
    "no_candidates", "already_in_library", "not_in_library", "llm_abstained", "validation_failed"
]


class AbstentionResponse(BaseModel):
    """La evidencia no alcanza, y el agente lo dice en lugar de inventar. No modifica nada."""

    response_type: Literal["abstention"] = "abstention"
    trace_id: str
    skill: str
    reason: AbstentionReason
    message: str


IntentResponse = Annotated[
    NoSkillResponse | RecommendationsResponse | ProposalResponse | AbstentionResponse,
    Field(discriminator="response_type"),
]

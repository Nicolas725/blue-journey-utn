from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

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

    selected_ids: Annotated[list[str], Field(min_length=1, max_length=5), AfterValidator(without_repeats)]
    current_view: View
    human_intent: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    constraints: Constraints


class NoSkillResponse(BaseModel):
    """El router no eligió: ninguna skill coincidió, o coincidió más de una."""

    response_type: Literal["no_skill"] = "no_skill"
    trace_id: str
    cause: Literal["none", "ambiguous"]
    message: str


# Con la segunda variante pasa a ser una unión discriminada por `response_type` (docs/contratos.md §4).
IntentResponse = NoSkillResponse

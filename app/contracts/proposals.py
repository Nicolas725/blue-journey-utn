"""La Propuesta: lo que el agente prepara, lo que lee el Oyente y lo que contesta.

Ver docs/contratos/cowork-y-llm.md §4 y docs/contratos/aprobacion-y-patch.md §6.
"""

from typing import Annotated, Any, Literal, Self

from pydantic import UUID4, BaseModel, ConfigDict, Field, StrictBool, model_validator

from app.contracts.audit import ProposalId
from app.contracts.text import StorableText

# El nombre de la skill que la creó. También nombra sus Tools: `propose_X` y `confirm_X`.
OperationType = Literal["add_to_library", "remove_from_library"]

# `APPROVED` dura lo que la transacción que aplica el cambio: nunca queda como estado final.
ProposalStatus = Literal["AWAITING_HUMAN_APPROVAL", "APPROVED", "COMMITTED", "CANCELLED_BY_HUMAN"]

# El único estado en el que el Oyente todavía puede decidir.
PENDING: ProposalStatus = "AWAITING_HUMAN_APPROVAL"

# Por qué no se pudo crear o resolver una Propuesta: el `reason` de docs/contratos/errores-y-auditoria.md §9.
# Es también el texto con el que las Tools del MCP rechazan el pedido.
RejectionReason = Literal["unknown_proposal", "forbidden_listener", "proposal_already_resolved", "patch_conflict"]


class ProposalRequest(BaseModel):
    """La entrada de las Tools `propose_*`."""

    model_config = ConfigDict(extra="forbid")

    proposal_id: ProposalId
    trace_id: UUID4
    listener_id: str
    skill_version: str
    selected_ids: list[str]
    album_ids: list[str] = Field(min_length=1)
    human_summary: str = Field(min_length=1)

    @model_validator(mode="after")
    def only_selected_albums(self) -> Self:
        if len(set(self.album_ids)) < len(self.album_ids) or not set(self.album_ids) <= set(self.selected_ids):
            raise ValueError("album_ids tiene que ser un subconjunto de selected_ids, sin repetir")
        return self


class DiffAlbum(BaseModel):
    title: str
    artist: str


class Diff(BaseModel):
    """Una fila de la tabla que lee el Oyente: un álbum y qué le pasaría."""

    id: str
    field: Literal["in_personal_library"] = "in_personal_library"
    current_value: bool
    proposed_value: bool
    album: DiffAlbum


class Proposal(BaseModel):
    """Una Propuesta recién creada, como la ve el Oyente."""

    proposal_id: ProposalId
    status: Literal["AWAITING_HUMAN_APPROVAL"] = "AWAITING_HUMAN_APPROVAL"
    human_summary: str
    diffs: list[Diff]
    json_patch: list[dict[str, Any]]


class ProposalCard(BaseModel):
    """Lo que el grafo le muestra al Oyente mientras espera en `human_gate`."""

    ui_component: Literal["HITL_DIFF_CARD"] = "HITL_DIFF_CARD"
    proposal: Proposal


class ApprovalRequest(BaseModel):
    """La decisión del Oyente: `POST /cowork/approve`"""

    model_config = ConfigDict(extra="forbid")

    proposal_id: ProposalId
    approved: StrictBool
    reviewed_by: StorableText


class CancelledProposal(BaseModel):
    status: Literal["CANCELLED_BY_HUMAN"] = "CANCELLED_BY_HUMAN"
    proposal_id: ProposalId
    trace_id: str


class CommittedProposal(BaseModel):
    status: Literal["COMMITTED"] = "COMMITTED"
    proposal_id: ProposalId
    trace_id: str
    # El de la Propuesta, con el `added_at` real: lleva la Biblioteca personal de antes a la de ahora.
    json_patch: list[dict[str, Any]]


ApprovalResponse = Annotated[CommittedProposal | CancelledProposal, Field(discriminator="status")]

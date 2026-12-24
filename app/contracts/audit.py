from typing import Annotated, Any, Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field

ProposalId = Annotated[str, Field(pattern=r"^HITL-[0-9A-F]{8}$")]

# `MCP_DISABLED` no está: con el MCP apagado nadie puede escribir en `audit_log`, va solo al log del servidor.
AuditStage = Literal[
    "INTENT_RECEIVED",
    "ROUTER_NO_SKILL",
    "SKILL_LOADED",
    "LLM_ANSWERED",
    "LLM_FALLBACK",
    "LLM_UNAVAILABLE",
    "VALIDATION_FAILED",
    "HARD_STOP",
    "ABSTENTION",
    "RECOMMENDATIONS_DELIVERED",
    "HITL_PROPOSAL_CREATED",
    "HITL_APPROVED",
    "MCP_TOOL_COMMITTED",
    "HITL_CANCELLED",
]


class AuditEvent(BaseModel):
    """Una fila de `audit_log`, sin `id` ni `ts`: los pone la base. Es la entrada de la Tool `log_event`."""

    model_config = ConfigDict(extra="forbid")

    trace_id: UUID4
    stage: AuditStage
    listener_id: str | None = None
    skill: str | None = None
    mcp_tool: str | None = None
    proposal_id: ProposalId | None = None
    reviewed_by: str | None = None
    detail: dict[str, Any] = {}

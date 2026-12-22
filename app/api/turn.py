"""Una vuelta de Co-Work: quién pide, qué pide y la traza que la une de punta a punta."""

import logging
from dataclasses import dataclass
from typing import Any

from app.api.mcp import call_tool
from app.contracts.audit import AuditEvent, AuditStage
from app.contracts.cowork import IntentRequest
from app.contracts.listeners import SeedListener

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Turn:
    trace_id: str
    listener: SeedListener
    intent: IntentRequest

    @property
    def listener_id(self) -> str:
        return self.listener.id

    async def record(self, stage: AuditStage, *, skill: str | None = None, detail: dict[str, Any]) -> None:
        """Deja la etapa en el log del servidor y en `audit_log`. Lanza `McpDisabled` si el MCP se cayó."""
        event = AuditEvent(
            trace_id=self.trace_id, stage=stage, listener_id=self.listener_id, skill=skill, detail=detail
        )
        logger.info("%s", event.model_dump_json(exclude_none=True))
        await call_tool("log_event", event.model_dump(mode="json"))

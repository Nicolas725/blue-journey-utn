"""Una vuelta de Co-Work: quién pide, qué pide y la traza que la une de punta a punta."""

import asyncio
import logging
from dataclasses import dataclass
from typing import Any

from app.api.mcp import call_tool
from app.contracts.audit import AuditEvent, AuditStage
from app.contracts.cowork import IntentRequest
from app.contracts.listeners import ListenerProfile

logger = logging.getLogger(__name__)

# Con cualquiera de estas etapas, la vuelta ya tiene su respuesta.
OUTCOMES: frozenset[AuditStage] = frozenset(
    ["ROUTER_NO_SKILL", "LLM_UNAVAILABLE", "ABSTENTION", "RECOMMENDATIONS_DELIVERED"]
)


@dataclass(frozen=True)
class Turn:
    trace_id: str
    listener: ListenerProfile
    intent: IntentRequest
    # El Hard Stop de la vuelta, corriendo desde que llegó el pedido.
    time_limit: asyncio.Timeout

    @property
    def listener_id(self) -> str:
        return self.listener.id

    def settle(self) -> None:
        """Deja de correr el tiempo: lo que sigue es escribir el resultado, y eso no se corta por la mitad.

        Hay que llamarla antes de toda Tool que modifique datos. Si no, el Oyente podría recibir `time_limit` por un
        cambio que el MCP llegó a guardar. Cada llamada al MCP tiene igual su propio límite.
        """
        self.time_limit.reschedule(None)

    async def record(self, stage: AuditStage, *, skill: str | None = None, detail: dict[str, Any]) -> None:
        """Deja la etapa en el log del servidor y en `audit_log`. Lanza `McpDisabled` si el MCP se cayó."""
        if stage in OUTCOMES:
            self.settle()
        event = AuditEvent(
            trace_id=self.trace_id, stage=stage, listener_id=self.listener_id, skill=skill, detail=detail
        )
        logger.info("%s", event.model_dump_json(exclude_none=True))
        await call_tool("log_event", event.model_dump(mode="json"))

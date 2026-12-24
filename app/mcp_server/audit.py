from typing import Any

from psycopg import AsyncConnection
from psycopg.types.json import Jsonb

from app.contracts.audit import AuditEvent


async def record_event(connection: AsyncConnection[Any], event: AuditEvent) -> None:
    """Guarda el evento en la transacción de quien llama."""
    await connection.execute(
        """
        INSERT INTO audit_log (trace_id, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail)
        VALUES (%(trace_id)s, %(stage)s, %(listener_id)s, %(skill)s, %(mcp_tool)s, %(proposal_id)s, %(reviewed_by)s,
                %(detail)s)
        """,
        {**event.model_dump(), "detail": Jsonb(event.detail)},
    )

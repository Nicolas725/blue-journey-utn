from typing import Annotated

from fastapi import Depends, Header
from psycopg import AsyncConnection
from psycopg.rows import DictRow

from app.api.database import Database
from app.api.errors import api_error
from app.contracts.listeners import ListenerProfile


async def find_listener(database: AsyncConnection[DictRow], listener_id: str | None) -> ListenerProfile:
    """El Oyente de `X-Listener-Id`. Identifica a nombre de quién llega el pedido; no autentica."""
    if listener_id:
        found = await database.execute("SELECT id, display_name, level FROM listeners WHERE id = %s", [listener_id])
        if row := await found.fetchone():
            return ListenerProfile(**row)
    raise api_error(400, "unknown_listener", "No sabemos quién sos. Elegí un Oyente en el Selector de Oyente.")


async def require_listener(database: Database, x_listener_id: Annotated[str | None, Header()] = None) -> str:
    return (await find_listener(database, x_listener_id)).id


CurrentListener = Annotated[str, Depends(require_listener)]

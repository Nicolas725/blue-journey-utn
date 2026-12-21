from typing import Annotated

from fastapi import Depends, Header

from app.api.database import Database
from app.api.errors import api_error


async def require_listener(database: Database, x_listener_id: Annotated[str | None, Header()] = None) -> str:
    """El id del Oyente de `X-Listener-Id`. Identifica a nombre de quién llega el pedido; no autentica."""
    if x_listener_id:
        found = await database.execute("SELECT 1 FROM listeners WHERE id = %s", [x_listener_id])
        if await found.fetchone():
            return x_listener_id
    raise api_error(400, "unknown_listener", "No sabemos quién sos. Elegí un Oyente en el Selector de Oyente.")


CurrentListener = Annotated[str, Depends(require_listener)]

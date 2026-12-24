from typing import Any

from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool

Pool = AsyncConnectionPool[AsyncConnection[DictRow]]


def create_pool(database_url: str, **connection_options: Any) -> Pool:
    """Pool de `api` o de `mcp`, cada uno con su rol.

    Revisa cada conexión antes de prestarla, así sobrevive a un reinicio de la base.
    """
    return AsyncConnectionPool(
        database_url,
        kwargs={"row_factory": dict_row, **connection_options},
        check=AsyncConnectionPool.check_connection,
        open=False,
    )

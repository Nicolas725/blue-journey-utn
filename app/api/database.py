from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Request
from psycopg import AsyncConnection
from psycopg.rows import DictRow, dict_row
from psycopg_pool import AsyncConnectionPool

Pool = AsyncConnectionPool[AsyncConnection[DictRow]]


def create_pool(database_url: str) -> Pool:
    """Pool del rol `bj_api`. Revisa cada conexión antes de prestarla, así sobrevive a un reinicio de la base."""
    return AsyncConnectionPool(
        database_url,
        kwargs={"row_factory": dict_row},
        check=AsyncConnectionPool.check_connection,
        open=False,
    )


async def get_connection(request: Request) -> AsyncIterator[AsyncConnection[DictRow]]:
    async with request.app.state.pool.connection() as connection:
        yield connection


Database = Annotated[AsyncConnection[DictRow], Depends(get_connection)]

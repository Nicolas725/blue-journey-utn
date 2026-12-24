"""La Biblioteca personal, leída igual desde los dos procesos.

`api` la publica y `mcp` calcula el JSON Patch sobre ella.
"""

from psycopg import AsyncConnection
from psycopg.rows import DictRow

from app.catalog import ARTIST
from app.contracts.library import LibraryAlbum, LibraryDocument

# Los que se agregaron juntos van por id, igual que en su JSON Patch: aplicarlo deja el mismo documento.
LIBRARY = f"""
SELECT albums.id, albums.title, {ARTIST} AS artist, personal_library.added_at, personal_library.proposal_id
FROM personal_library
JOIN albums ON albums.id = personal_library.album_id
WHERE personal_library.listener_id = %s
ORDER BY personal_library.added_at, albums.id COLLATE "C"
"""


async def read_library(connection: AsyncConnection[DictRow], listener_id: str) -> LibraryDocument:
    """El documento `{"library": …}` de un Oyente, dentro de la transacción de quien llama."""
    rows = await (await connection.execute(LIBRARY, [listener_id])).fetchall()
    return LibraryDocument(library={row["id"]: LibraryAlbum(**row) for row in rows})

from fastapi import APIRouter

from app.api.current_listener import CurrentListener
from app.api.database import Database
from app.api.errors import api_error
from app.catalog import ALBUM_COLUMNS, ALBUM_TABLES, read_album
from app.contracts.albums import Album, AlbumDetail, AlbumsResponse
from app.contracts.text import StorableText

router = APIRouter()

CATALOG = f"""
SELECT {ALBUM_COLUMNS}, personal_library.album_id IS NOT NULL AS in_personal_library
FROM {ALBUM_TABLES}
LEFT JOIN personal_library ON personal_library.album_id = albums.id AND personal_library.listener_id = %s
ORDER BY array_position(ARRAY['jazz', 'bridge', 'blues'], main_style.family), albums.year, albums.title
"""

IN_LIBRARY = "SELECT FROM personal_library WHERE listener_id = %s AND album_id = %s"


@router.get("/api/albums")
async def list_albums(database: Database, listener_id: CurrentListener) -> AlbumsResponse:
    rows = await (await database.execute(CATALOG, [listener_id])).fetchall()
    return AlbumsResponse(albums=[Album(**row) for row in rows])


@router.get("/api/albums/{album_id}")
async def get_album(database: Database, listener_id: CurrentListener, album_id: StorableText) -> AlbumDetail:
    album = await read_album(database, album_id)
    if album is None:
        raise api_error(404, "unknown_album", "Ese álbum no está en el Catálogo semilla.")
    in_library = await database.execute(IN_LIBRARY, [listener_id, album_id])
    return AlbumDetail(**album.model_dump(), in_personal_library=in_library.rowcount > 0)

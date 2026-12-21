from fastapi import APIRouter

from app.api.current_listener import CurrentListener
from app.api.database import Database
from app.api.errors import api_error
from app.catalog import ARTIST
from app.contracts.albums import Album, AlbumDetail, AlbumMusician, AlbumsResponse

router = APIRouter()

ALBUMS = f"""
SELECT
    albums.id, albums.title, albums.year, albums.label, main_style.family,
    albums.documentary_summary AS summary, albums.source_url,
    {ARTIST} AS artist,
    (
        SELECT array_agg(styles.name ORDER BY album_styles.is_main DESC, styles.name)
        FROM album_styles
        JOIN styles ON styles.id = album_styles.style_id
        WHERE album_styles.album_id = albums.id
    ) AS styles,
    EXISTS (
        SELECT FROM personal_library
        WHERE personal_library.album_id = albums.id AND personal_library.listener_id = %(listener_id)s
    ) AS in_personal_library
FROM albums
JOIN album_styles AS main ON main.album_id = albums.id AND main.is_main
JOIN styles AS main_style ON main_style.id = main.style_id
"""

CATALOG = f"""
{ALBUMS}
ORDER BY array_position(ARRAY['jazz', 'bridge', 'blues'], main_style.family), albums.year, albums.title
"""

ONE_ALBUM = f"{ALBUMS} WHERE albums.id = %(album_id)s"

MUSICIANS = """
SELECT musicians.name, album_musicians.role, album_musicians.instrument
FROM album_musicians
JOIN musicians ON musicians.id = album_musicians.musician_id
WHERE album_musicians.album_id = %s
ORDER BY array_position(ARRAY['leader', 'sideman', 'producer'], album_musicians.role), musicians.name
"""


@router.get("/api/albums")
async def list_albums(database: Database, listener_id: CurrentListener) -> AlbumsResponse:
    rows = await (await database.execute(CATALOG, {"listener_id": listener_id})).fetchall()
    return AlbumsResponse(albums=[Album(**row) for row in rows])


@router.get("/api/albums/{album_id}")
async def get_album(database: Database, listener_id: CurrentListener, album_id: str) -> AlbumDetail:
    album = await (await database.execute(ONE_ALBUM, {"listener_id": listener_id, "album_id": album_id})).fetchone()
    if album is None:
        raise api_error(404, "unknown_album", "Ese álbum no está en el Catálogo semilla.")
    musicians = await (await database.execute(MUSICIANS, [album_id])).fetchall()
    return AlbumDetail(**album, musicians=[AlbumMusician(**musician) for musician in musicians])

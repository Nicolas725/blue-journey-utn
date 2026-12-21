from fastapi import APIRouter

from app.api.current_listener import CurrentListener
from app.api.database import Database
from app.contracts.albums import Album, AlbumsResponse

router = APIRouter()

ALBUMS = """
SELECT
    albums.id, albums.title, albums.year, albums.label, main_style.family,
    (
        SELECT string_agg(DISTINCT musicians.name, ' & ' ORDER BY musicians.name)
        FROM album_musicians
        JOIN musicians ON musicians.id = album_musicians.musician_id
        WHERE album_musicians.album_id = albums.id AND album_musicians.role = 'leader'
    ) AS artist,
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
ORDER BY array_position(ARRAY['jazz', 'bridge', 'blues'], main_style.family), albums.year, albums.title
"""


@router.get("/api/albums")
async def list_albums(database: Database, listener_id: CurrentListener) -> AlbumsResponse:
    rows = await (await database.execute(ALBUMS, {"listener_id": listener_id})).fetchall()
    return AlbumsResponse(albums=[Album(**row) for row in rows])

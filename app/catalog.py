"""Lecturas del Catálogo semilla que comparten las consultas de `api` y de `mcp`."""

from psycopg import AsyncConnection
from psycopg.rows import DictRow

from app.contracts.albums import AlbumMusician, AlbumRecord

# El artista de una fila de `albums`: sus líderes, unidos con " & ".
ARTIST = """(
    SELECT string_agg(DISTINCT musicians.name, ' & ' ORDER BY musicians.name)
    FROM album_musicians
    JOIN musicians ON musicians.id = album_musicians.musician_id
    WHERE album_musicians.album_id = albums.id AND album_musicians.role = 'leader'
)"""

# Las columnas de `CatalogAlbum` y de dónde salen.
ALBUM_COLUMNS = f"""
    albums.id, albums.title, albums.year, albums.label, main_style.family,
    {ARTIST} AS artist,
    (
        SELECT array_agg(styles.name ORDER BY album_styles.is_main DESC, styles.name)
        FROM album_styles
        JOIN styles ON styles.id = album_styles.style_id
        WHERE album_styles.album_id = albums.id
    ) AS styles
"""
ALBUM_TABLES = """
    albums
    JOIN album_styles AS main ON main.album_id = albums.id AND main.is_main
    JOIN styles AS main_style ON main_style.id = main.style_id
"""

RECORD = f"""
SELECT {ALBUM_COLUMNS}, albums.documentary_summary AS summary, albums.source_url
FROM {ALBUM_TABLES}
WHERE albums.id = %s
"""

MUSICIANS = """
SELECT musicians.name, album_musicians.role, album_musicians.instrument
FROM album_musicians
JOIN musicians ON musicians.id = album_musicians.musician_id
WHERE album_musicians.album_id = %s
ORDER BY array_position(ARRAY['leader', 'sideman', 'producer'], album_musicians.role), musicians.name
"""


async def read_album(connection: AsyncConnection[DictRow], album_id: str) -> AlbumRecord | None:
    """La ficha documental de un álbum, o `None` si no está en el Catálogo semilla."""
    album = await (await connection.execute(RECORD, [album_id])).fetchone()
    if album is None:
        return None
    musicians = await (await connection.execute(MUSICIANS, [album_id])).fetchall()
    return AlbumRecord(**album, musicians=[AlbumMusician(**musician) for musician in musicians])

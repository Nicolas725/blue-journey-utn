"""Lecturas del Catálogo semilla que comparten las consultas de `api` y de `mcp`."""

# El artista de una fila de `albums`: sus líderes, unidos con " & ".
ARTIST = """(
    SELECT string_agg(DISTINCT musicians.name, ' & ' ORDER BY musicians.name)
    FROM album_musicians
    JOIN musicians ON musicians.id = album_musicians.musician_id
    WHERE album_musicians.album_id = albums.id AND album_musicians.role = 'leader'
)"""

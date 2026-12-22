from typing import Literal

from pydantic import BaseModel

Family = Literal["jazz", "bridge", "blues"]
MusicianRole = Literal["leader", "sideman", "producer"]


class CatalogAlbum(BaseModel):
    """Los datos de un álbum del Catálogo semilla que no dependen del Oyente."""

    id: str
    title: str
    artist: str
    year: int
    label: str
    family: Family
    styles: list[str]


class Album(CatalogAlbum):
    """Un álbum como lo muestran las vistas. No tiene tapa: la dibuja la webapp."""

    in_personal_library: bool


class AlbumsResponse(BaseModel):
    """`GET /api/albums`"""

    albums: list[Album]


class AlbumMusician(BaseModel):
    """Un músico en un álbum. Quien cumple dos roles aparece una vez por cada uno."""

    name: str
    role: MusicianRole
    instrument: str


class AlbumRecord(CatalogAlbum):
    """El Resource `bluejourney://album/{album_id}`: la ficha documental, sin nada del Oyente."""

    summary: str
    musicians: list[AlbumMusician]
    source_url: str


class AlbumDetail(AlbumRecord):
    """`GET /api/albums/{album_id}`: la ficha."""

    in_personal_library: bool

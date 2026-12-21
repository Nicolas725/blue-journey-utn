from typing import Literal

from pydantic import BaseModel

Family = Literal["jazz", "bridge", "blues"]


class Album(BaseModel):
    """Un álbum del Catálogo semilla, como lo muestran las vistas. No tiene tapa: la dibuja la webapp."""

    id: str
    title: str
    artist: str
    year: int
    label: str
    family: Family
    styles: list[str]
    in_personal_library: bool


class AlbumsResponse(BaseModel):
    """`GET /api/albums`"""

    albums: list[Album]


class AlbumMusician(BaseModel):
    """Un músico en un álbum. Quien cumple dos roles aparece una vez por cada uno."""

    name: str
    role: Literal["leader", "sideman", "producer"]
    instrument: str


class AlbumDetail(Album):
    """`GET /api/albums/{album_id}`: la ficha."""

    summary: str
    musicians: list[AlbumMusician]
    source_url: str

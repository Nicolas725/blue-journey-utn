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

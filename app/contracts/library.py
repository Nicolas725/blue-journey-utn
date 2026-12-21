from datetime import datetime

from pydantic import BaseModel


class LibraryAlbum(BaseModel):
    """Un disco de la Biblioteca personal. `proposal_id` es nulo solo en los que precarga el seed."""

    title: str
    artist: str
    added_at: datetime
    proposal_id: str | None


class LibraryDocument(BaseModel):
    """`GET /api/library`: el documento base del JSON Patch, indexado por `album_id`."""

    library: dict[str, LibraryAlbum]

from typing import Literal

from pydantic import BaseModel

ConnectionType = Literal["documentary_relation", "shared_musician", "same_style", "same_label", "bridge_musician"]


class Evidence(BaseModel):
    """Un camino del Catálogo semilla que une un álbum seleccionado con otro."""

    connection_type: ConnectionType
    # Empieza en el álbum seleccionado y termina en el candidato.
    evidence_path: list[str]
    # El mismo camino en palabras, en español: lo leen el modelo y el Oyente.
    detail: str
    source_url: str


class CandidatePath(Evidence):
    """Una fila de `bluejourney://album/{album_id}/candidates`."""

    album_id: str
    hop: Literal[1, 2]


class Candidate(BaseModel):
    """Un álbum que el modelo puede recomendar, con todos los caminos que lo unen a la selección."""

    album_id: str
    hop: Literal[1, 2]
    # Con cuántos de los álbumes seleccionados conecta.
    matches: int
    evidence: list[Evidence]


class Recommendation(BaseModel):
    """Un álbum recomendado, como lo recibe la webapp. Del modelo solo salen la elección y `explanation`."""

    album_id: str
    title: str
    artist: str
    explanation: str
    evidence: list[Evidence]

"""Qué candidatos recibe el modelo, a partir de los caminos que devolvió el MCP (docs/contratos.md §11)."""

from collections.abc import Collection, Iterable
from itertools import chain, zip_longest
from typing import Any

from app.agent.hard_stops import hard_stops
from app.contracts.recommendations import Candidate, CandidatePath, Evidence

PATHS_FOR_THE_MODEL = 3


def assemble_candidates(paths: Iterable[CandidatePath], excluded: Collection[str]) -> list[Candidate]:
    """Agrupa los caminos por álbum, sin los excluidos, y deja los más cercanos.

    A igual `hop` se mantiene el orden del Resource, que va de la conexión más fuerte a la más débil.
    """
    by_album: dict[str, list[CandidatePath]] = {}
    for path in paths:
        if path.album_id not in excluded:
            by_album.setdefault(path.album_id, []).append(path)

    candidates = [
        Candidate(
            album_id=album_id,
            hop=min(path.hop for path in found),
            matches=len({path.evidence_path[0] for path in found}),
            evidence=[Evidence(**path.model_dump(include=set(Evidence.model_fields))) for path in taking_turns(found)],
        )
        for album_id, found in by_album.items()
    ]
    return sorted(candidates, key=lambda candidate: candidate.hop)[: hard_stops().max_candidates]


def taking_turns(paths: list[CandidatePath]) -> list[CandidatePath]:
    """Un camino de cada álbum seleccionado por vez: los primeros los cubren a todos, cada uno con el más fuerte."""
    by_selected: dict[str, list[CandidatePath]] = {}
    for path in paths:
        by_selected.setdefault(path.evidence_path[0], []).append(path)
    return [path for path in chain.from_iterable(zip_longest(*by_selected.values())) if path]


def for_the_model(candidate: Candidate) -> dict[str, Any]:
    """El candidato como lo lee el modelo: solo sus caminos más fuertes y sin `source_url`, que él nunca escribe.

    Con todos los caminos, 5 álbumes seleccionados pasan el límite de tokens por minuto del plan gratuito de Groq.
    Queda siempre al menos un camino por cada álbum seleccionado con el que conecta.
    """
    strongest = candidate.evidence[: max(PATHS_FOR_THE_MODEL, candidate.matches)]
    return {
        **candidate.model_dump(exclude={"evidence"}),
        "evidence": [path.model_dump(exclude={"source_url"}) for path in strongest],
    }

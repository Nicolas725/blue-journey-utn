"""Qué candidatos recibe el modelo, a partir de los caminos que devolvió el MCP (docs/contratos/skills-y-mcp.md §11)."""

from collections.abc import Callable, Collection, Iterable
from itertools import chain, zip_longest
from typing import Any

from app.agent.hard_stops import hard_stops
from app.contracts.recommendations import Candidate, CandidatePath, Evidence

PATHS_FOR_THE_MODEL = 3


def assemble_candidates(paths: Iterable[CandidatePath], excluded: Collection[str]) -> list[Candidate]:
    """Agrupa los caminos por álbum, sin los excluidos, y reparte los lugares entre los álbumes seleccionados.

    `paths` trae los caminos en el orden de `selected_ids` y, dentro de cada uno, en el del Resource: por `hop` y de
    la conexión más fuerte a la más débil. Ese orden es el que desempata.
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
            evidence=[
                Evidence(**path.model_dump(include=set(Evidence.model_fields)))
                # Los primeros caminos cubren a todos los seleccionados, cada uno con el más fuerte.
                for path in taking_turns(found, selected_album=lambda path: path.evidence_path[0])
            ],
        )
        for album_id, found in by_album.items()
    ]
    in_common = [candidate for candidate in candidates if candidate.matches > 1]
    of_one_album = [candidate for candidate in candidates if candidate.matches == 1]
    return [
        *sorted(in_common, key=lambda candidate: (-candidate.matches, candidate.hop)),
        *taking_turns(of_one_album, selected_album=lambda candidate: candidate.evidence[0].evidence_path[0]),
    ][: hard_stops().max_candidates]


def taking_turns[T](items: Iterable[T], selected_album: Callable[[T], str]) -> list[T]:
    """Uno de cada álbum seleccionado por vez. Cuando uno se queda sin ninguno, siguen los demás."""
    by_selected: dict[str, list[T]] = {}
    for item in items:
        by_selected.setdefault(selected_album(item), []).append(item)
    return [item for item in chain.from_iterable(zip_longest(*by_selected.values())) if item is not None]


def supporting_paths(evidence: list[Evidence]) -> list[Evidence]:
    """Los caminos que respaldan una explicación: los que puede leer el modelo y los que acepta el control de nombres.

    Un puente no cuenta si su álbum seleccionado ya se conecta directo. El que une Kind of Blue con Blue Train pasa
    por Cannonball Adderley, que no toca en Blue Train: si contara, la explicación podría ubicarlo ahí.
    """
    direct = {path.evidence_path[0] for path in evidence if path.connection_type != "bridge_musician"}
    return [
        path for path in evidence if path.connection_type != "bridge_musician" or path.evidence_path[0] not in direct
    ]


def for_the_model(candidate: Candidate) -> dict[str, Any]:
    """El candidato como lo lee el modelo: solo sus caminos más fuertes y sin `source_url`, que él nunca escribe.

    Con todos los caminos, 5 álbumes seleccionados pasan el límite de tokens por minuto del plan gratuito de Groq.
    Queda siempre al menos un camino por cada álbum seleccionado con el que conecta.
    """
    strongest = supporting_paths(candidate.evidence)[: max(PATHS_FOR_THE_MODEL, candidate.matches)]
    return {
        **candidate.model_dump(exclude={"evidence"}),
        "evidence": [path.model_dump(exclude={"source_url"}) for path in strongest],
    }

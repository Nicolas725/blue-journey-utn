"""El control de nombres: qué músicos, discos y sellos puede nombrar una explicación (contratos §5)."""

import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import cache

from pydantic import TypeAdapter, ValidationError

from app.api.skills import normalize
from app.contracts.seed_catalog import SeedAlbum, SeedCatalog
from app.seed import SEED_CATALOG_FILE


def is_name_control_enabled() -> bool:
    """Encendido, salvo que `NAME_CONTROL_ENABLED` diga lo contrario. Con un valor inválido lanza `ValueError`."""
    value = os.environ.get("NAME_CONTROL_ENABLED") or "true"
    try:
        return TypeAdapter(bool).validate_python(value)
    except ValidationError:
        # El error de Pydantic no dice de qué variable habla.
        raise ValueError(f"NAME_CONTROL_ENABLED tiene que ser `true` o `false`, y vale {value!r}") from None


@dataclass
class Mention:
    """Una forma de nombrar algo del Catálogo semilla: un nombre completo o un apellido."""

    text: str
    # Los nombres completos a los que puede referirse. Un apellido puede ser de varios músicos, como Jones.
    refers_to: set[str] = field(default_factory=set)


class CatalogNames:
    """Reconoce los nombres del Catálogo semilla en un texto, sin distinguir mayúsculas, tildes ni signos."""

    def __init__(self, catalog: SeedCatalog) -> None:
        self._albums = {album.id: album for album in catalog.albums}
        self._musicians = {musician.id: musician.name for musician in catalog.musicians}
        # Por su forma normalizada, que es como se los busca.
        self._mentions: dict[str, Mention] = {}
        for name in self._musicians.values():
            self._add(name, refers_to=name)
            self._add(name.split()[-1], refers_to=name)
        for album in catalog.albums:
            self._add(album.title, refers_to=album.title)
            self._add(album.label, refers_to=album.label)
        # Primero las más largas: «Moanin' in the Moonlight» no nombra a «Moanin'», ni «Mingus Ah Um» a Mingus.
        longest_first = sorted(self._mentions, key=len, reverse=True)
        self._pattern = re.compile(f"(?:{'|'.join(re.escape(form) for form in longest_first)})(?= |$)")

    def _add(self, text: str, *, refers_to: str) -> None:
        self._mentions.setdefault(normalize(text), Mention(text)).refers_to.add(refers_to)

    def unsupported(self, text: str, *, evidence: Iterable[str], album_ids: Iterable[str]) -> list[str]:
        """Los nombres de `text` que no están en `evidence` ni son el título o el artista de uno de esos álbumes.

        De un apellido compartido alcanza con que uno de sus músicos esté.
        """
        supported = {name for detail in evidence for mention in self._found_in(detail) for name in mention.refers_to}
        for album_id in album_ids:
            supported |= {self._albums[album_id].title, *self._leaders(self._albums[album_id])}
        return [mention.text for mention in self._found_in(text) if not mention.refers_to & supported]

    def _leaders(self, album: SeedAlbum) -> list[str]:
        return [self._musicians[credit.musician_id] for credit in album.musicians if credit.role == "leader"]

    def _found_in(self, text: str) -> list[Mention]:
        """En el orden del texto y sin repetir."""
        return [self._mentions[form] for form in dict.fromkeys(self._pattern.findall(normalize(text)))]


@cache
def catalog_names() -> CatalogNames:
    """Sale del JSON y no de la base: el seed deja la base igual, y así no hace falta leerla en cada vuelta."""
    return CatalogNames(SeedCatalog.model_validate_json(SEED_CATALOG_FILE.read_text(encoding="utf-8")))

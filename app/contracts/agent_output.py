"""Lo que el LLM devuelve en cada skill (docs/contratos/cowork-y-llm.md §5).

Nunca incluye evidencia: la agrega el código.
"""

from abc import ABC, abstractmethod
from collections.abc import Iterator

from pydantic import BaseModel, ConfigDict

MAX_EXPLANATION_CHARACTERS = 400


class StrictOutput(BaseModel):
    """Sin campos opcionales ni extras: es lo que pide el modo estricto de los proveedores."""

    model_config = ConfigDict(extra="forbid")


class Abstention(StrictOutput):
    reason: str


class AgentOutput(StrictOutput, ABC):
    """Base de la salida de cada skill: lo que el validador (`app/agent/validator.py`) necesita saber de ella.

    Los límites no van como `Field`: entrarían en el esquema JSON, y el modo estricto no los acepta en todos los
    proveedores.
    """

    abstention: Abstention | None

    @abstractmethod
    def chosen_ids(self) -> list[str]:
        """Los álbumes que eligió el modelo, tal como los escribió."""

    @abstractmethod
    def text_errors(self) -> Iterator[str]:
        """Qué tienen de malo los textos que lee el Oyente, en inglés: lo lee el modelo para corregirse."""


class LibraryChangeOutput(AgentOutput):
    """Lo común a agregar y a quitar. Cada skill tiene su subclase: su nombre es el del esquema que recibe el modelo."""

    album_ids: list[str]
    human_summary: str

    def chosen_ids(self) -> list[str]:
        return self.album_ids

    def text_errors(self) -> Iterator[str]:
        if not self.human_summary.strip():
            yield "human_summary is empty"
        # PostgreSQL no lo guarda, y este texto va a `proposals`.
        if "\0" in self.human_summary:
            yield "human_summary has a null character"


class AddToLibraryOutput(LibraryChangeOutput):
    pass


class RemoveFromLibraryOutput(LibraryChangeOutput):
    pass


class RecommendationPick(StrictOutput):
    album_id: str
    explanation: str


class RecommendOutput(AgentOutput):
    recommendations: list[RecommendationPick]

    def chosen_ids(self) -> list[str]:
        return [pick.album_id for pick in self.recommendations]

    def text_errors(self) -> Iterator[str]:
        for index, pick in enumerate(self.recommendations):
            if not pick.explanation.strip():
                yield f"recommendations.{index}.explanation is empty"
            elif len(pick.explanation) > MAX_EXPLANATION_CHARACTERS:
                yield (
                    f"recommendations.{index}.explanation has {len(pick.explanation)} characters, "
                    f"and the maximum is {MAX_EXPLANATION_CHARACTERS}"
                )

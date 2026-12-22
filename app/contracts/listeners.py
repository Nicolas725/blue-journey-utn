from typing import Literal

from pydantic import BaseModel


ListenerLevel = Literal["beginner", "intermediate"]

# La Biblioteca personal con la que arrancan todos los Oyentes. También es a la que vuelven las pruebas.
INITIAL_LIBRARY = ["kind-of-blue-1959", "folk-singer-1964"]


class Listener(BaseModel):
    """Un Oyente, como lo ve el Selector de Oyente."""

    id: str
    display_name: str


class ListenersResponse(BaseModel):
    """`GET /api/listeners`"""

    listeners: list[Listener]


class ListenerProfile(Listener):
    """Un Oyente con su nivel, como lo carga el seed y como lo conoce el agente. `GET /api/listeners` no lo muestra."""

    level: ListenerLevel

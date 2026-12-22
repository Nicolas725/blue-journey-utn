from typing import Literal

from pydantic import BaseModel


ListenerLevel = Literal["beginner", "intermediate"]


class Listener(BaseModel):
    """Un Oyente, como lo ve el Selector de Oyente."""

    id: str
    display_name: str


class ListenersResponse(BaseModel):
    """`GET /api/listeners`"""

    listeners: list[Listener]


class SeedListener(Listener):
    """Un Oyente tal como lo carga el seed."""

    level: ListenerLevel

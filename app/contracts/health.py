from typing import Literal

from pydantic import BaseModel


class Health(BaseModel):
    """`GET /health` de `api` y de `mcp`: `ok` si está listo para atender. Solo `mcp` puede estar `disabled`."""

    status: Literal["ok", "disabled"] = "ok"

from typing import Literal

from pydantic import BaseModel


class Health(BaseModel):
    """`GET /health` de `api` y de `mcp`: el proceso está listo para atender."""

    status: Literal["ok"] = "ok"

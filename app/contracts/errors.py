from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Contenido de `detail` en todos los errores propios (docs/contratos.md §9)."""

    reason: str
    message: str
    trace_id: str | None = None

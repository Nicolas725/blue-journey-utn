from pydantic import BaseModel


# Con el MCP apagado lo dicen los dos frenos: la API antes de cada vuelta y el propio servidor MCP ante cualquier Tool.
MCP_DISABLED_MESSAGE = "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos."


class ErrorDetail(BaseModel):
    """Contenido de `detail` en todos los errores propios (docs/contratos/errores-y-auditoria.md §9)."""

    reason: str
    message: str
    trace_id: str | None = None

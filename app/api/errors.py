from fastapi import HTTPException

from app.contracts.errors import ErrorDetail


def api_error(status_code: int, reason: str, message: str, trace_id: str | None = None) -> HTTPException:
    """Error propio con el formato del contrato (docs/contratos.md §9), listo para `raise`."""
    detail = ErrorDetail(reason=reason, message=message, trace_id=trace_id)
    return HTTPException(status_code, detail=detail.model_dump())

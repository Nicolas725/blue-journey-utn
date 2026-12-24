import json

from fastapi import HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError

from app.contracts.errors import ErrorDetail


def api_error(status_code: int, reason: str, message: str, trace_id: str | None = None) -> HTTPException:
    """Error propio con el formato del contrato (docs/contratos/errores-y-auditoria.md §9), listo para `raise`."""
    detail = ErrorDetail(reason=reason, message=message, trace_id=trace_id)
    return HTTPException(status_code, detail=detail.model_dump())


async def answer_invalid_request(request: Request, error: RequestValidationError) -> Response:
    """El `422` de FastAPI, escrito en ASCII.

    Repite lo que mandó el pedido, y un sustituto UTF-16 suelto no se puede codificar en UTF-8: terminaba en un `500`.
    """
    content = json.dumps({"detail": jsonable_encoder(error.errors())})
    return Response(content, status_code=422, media_type="application/json")

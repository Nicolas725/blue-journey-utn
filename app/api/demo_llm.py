"""Proveedores LLM que fallan a propósito, para mostrar la rotación y el límite de tiempo sin gastar cuotas externas.

La API se llama a sí misma por HTTP: en la cadena figuran como `mock429` y `mockslow`
(docs/contratos/webapp-y-pruebas.md §13).
"""

import asyncio
import os

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from app.agent.hard_stops import hard_stops


async def require_demo_mode() -> None:
    if os.environ.get("DEMO_MODE") != "1":
        raise HTTPException(404)


router = APIRouter(dependencies=[Depends(require_demo_mode)], include_in_schema=False)


@router.post("/mock-llm/v1/chat/completions")
async def answer_rate_limit() -> JSONResponse:
    error = {"message": "simulated rate limit", "type": "rate_limit_exceeded"}
    return JSONResponse({"error": error}, status_code=429, headers={"retry-after": "30"})


@router.post("/mock-slow/v1/chat/completions")
async def answer_too_late(request: Request) -> JSONResponse:
    """Tarda más que el límite por proveedor. Termina antes si quien llamó ya se cansó de esperar."""
    try:
        async with asyncio.timeout(hard_stops().llm_timeout_seconds + 5):
            while not await request.is_disconnected():
                await asyncio.sleep(0.1)
    except TimeoutError:
        pass
    return JSONResponse({"error": {"message": "simulated slow provider", "type": "timeout"}}, status_code=504)

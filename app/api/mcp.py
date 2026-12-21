"""Lo que la API necesita saber del servidor MCP."""

import os

import httpx


async def is_mcp_enabled() -> bool:
    """Pregunta al `/health` del MCP. Detenido, colgado o con `MCP_ENABLED=false`, para la API está apagado."""
    try:
        async with httpx.AsyncClient(timeout=1) as client:
            response = await client.get(f"{os.environ['MCP_URL']}/health")
    except httpx.TransportError:
        return False
    return response.status_code == httpx.codes.OK

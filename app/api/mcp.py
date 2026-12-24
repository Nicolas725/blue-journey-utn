"""Todo lo que la API habla con el servidor MCP. Si no contesta, la vuelta termina en `503 mcp_disabled`."""

import asyncio
import json
import os
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
from fastmcp import Client
from fastmcp.exceptions import MCPError, ToolError
from mcp.types import TextResourceContents

CALL_TIMEOUT_SECONDS = 5


class McpDisabled(Exception):
    """El MCP está apagado o dejó de contestar. `app.api.cowork` la convierte en `503 mcp_disabled`."""


class McpAnswerLost(McpDisabled):
    """El pedido pudo haberse cumplido: el MCP se cayó o se colgó sin contestar."""


async def is_mcp_enabled() -> bool:
    """Pregunta al `/health` del MCP. Detenido, colgado o con `MCP_ENABLED=false`, para la API está apagado."""
    try:
        async with httpx.AsyncClient(timeout=1) as client:
            response = await client.get(f"{os.environ['MCP_URL']}/health")
    except httpx.TransportError:
        return False
    return response.status_code == httpx.codes.OK


async def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    """Llama a una Tool y devuelve su JSON. Lanza `McpDisabled` si el MCP se cayó o se apagó.

    Si es `McpAnswerLost`, la Tool pudo haber guardado sus cambios.
    """
    return (await ask_server(lambda client: client.call_tool(name, arguments))).structured_content


async def read_resource(uri: str) -> Any:
    """Lee un Resource y devuelve su JSON. Lanza `McpDisabled` si el MCP se cayó o se apagó."""
    [content] = await ask_server(lambda client: client.read_resource(uri))
    if not isinstance(content, TextResourceContents):
        raise TypeError(f"El MCP Resource {uri} no devolvió texto")
    return json.loads(content.text)


async def read_albums(album_ids: list[str]) -> list[dict[str, Any]]:
    return await asyncio.gather(*(read_resource(f"bluejourney://album/{album_id}") for album_id in album_ids))


async def ask_server[Answer](request: Callable[[Client], Awaitable[Answer]]) -> Answer:
    try:
        async with asyncio.timeout(CALL_TIMEOUT_SECONDS), Client(f"{os.environ['MCP_URL']}/mcp") as client:
            return await request(client)
    except (ToolError, MCPError) as error:
        # Contestó con un error: puede ser el freno de `MCP_ENABLED=false` o un rechazo propio de la Tool o el Resource.
        if await is_mcp_enabled():
            raise
        # Una Tool que contestó con un error no guardó nada. Un corte del protocolo no dice hasta dónde llegó.
        raise (McpDisabled if isinstance(error, ToolError) else McpAnswerLost) from error
    except Exception as error:
        # Según el momento de la caída, el cliente lanza tipos de error distintos (RuntimeError, httpx, TimeoutError…).
        raise McpAnswerLost from error

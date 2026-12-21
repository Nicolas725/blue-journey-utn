"""El servidor MCP corre como proceso aparte y se alcanza por HTTP."""

import asyncio

import httpx
from fastmcp import Client


def test_health_answers_while_the_server_runs(mcp_url: str) -> None:
    response = httpx.get(f"{mcp_url}/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_mcp_clients_connect_over_streamable_http(mcp_url: str) -> None:
    async def connect() -> bool:
        async with Client(f"{mcp_url}/mcp") as client:
            return client.is_connected()

    assert asyncio.run(connect())

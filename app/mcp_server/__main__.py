"""Proceso MCP: `python -m app.mcp_server` (Streamable HTTP en :8001/mcp)."""

import os

from app.mcp_server.server import mcp

if __name__ == "__main__":
    # Los tests levantan un segundo servidor en otro puerto. En Compose siempre es el 8001.
    port = int(os.environ.get("MCP_LISTEN_PORT", "8001"))
    mcp.run(transport="http", host="0.0.0.0", port=port, stateless_http=True, show_banner=False)

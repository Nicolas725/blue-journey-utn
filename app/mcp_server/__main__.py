"""Proceso MCP: `python -m app.mcp_server` (Streamable HTTP en :8001/mcp)."""

from app.mcp_server.server import mcp

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8001, stateless_http=True, show_banner=False)

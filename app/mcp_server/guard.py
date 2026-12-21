from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools import ToolResult
from mcp_types import CallToolRequestParams


class SwitchedOffGuard(Middleware):
    """Con `MCP_ENABLED=false` rechaza toda Tool, aunque la llamen directo sin pasar por FastAPI."""

    async def on_call_tool(
        self,
        context: MiddlewareContext[CallToolRequestParams],
        call_next: CallNext[CallToolRequestParams, ToolResult],
    ) -> ToolResult:
        raise ToolError("El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.")

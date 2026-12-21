from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.contracts.health import Health

mcp = FastMCP("blue-journey")


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    return JSONResponse(Health().model_dump())

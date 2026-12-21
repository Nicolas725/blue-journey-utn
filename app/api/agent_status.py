from fastapi import APIRouter

from app.api.mcp import is_mcp_enabled
from app.contracts.agent_status import AgentStatus

router = APIRouter()


@router.get("/api/agent-status")
async def agent_status() -> AgentStatus:
    return AgentStatus(mcp_enabled=await is_mcp_enabled())

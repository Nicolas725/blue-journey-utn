from pydantic import BaseModel


class AgentStatus(BaseModel):
    """`GET /api/agent-status`"""

    mcp_enabled: bool

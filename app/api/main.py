import logging.config
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import agent_status, albums, cowork, library, listeners
from app.api.mcp import McpDisabled
from app.api.skills import create_skill_router
from app.contracts.health import Health
from app.database import create_pool

# Sin esto, las etapas de cada vuelta (nivel INFO) no llegan al log del servidor.
logging.config.dictConfig(
    {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"plain": {"format": "%(levelname)s:     %(name)s %(message)s"}},
        "handlers": {"stderr": {"class": "logging.StreamHandler", "formatter": "plain"}},
        "loggers": {"app": {"level": "INFO", "handlers": ["stderr"]}},
    }
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.skill_router = create_skill_router()
    async with create_pool(os.environ["DATABASE_URL_API"]) as pool:
        app.state.pool = pool
        yield


app = FastAPI(title="Blue Journey", lifespan=lifespan)
app.include_router(listeners.router)
app.include_router(albums.router)
app.include_router(library.router)
app.include_router(agent_status.router)
app.include_router(cowork.router)
app.add_exception_handler(McpDisabled, cowork.answer_mcp_disabled)


@app.get("/health")
async def health() -> Health:
    return Health()

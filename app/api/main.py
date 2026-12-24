import logging.config
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.types import ExceptionHandler

from app.agent.catalog_names import is_name_control_enabled
from app.agent.graph import open_agent
from app.agent.hard_stops import hard_stops
from app.agent.library_change import ProposalRejected
from app.agent.providers import configured_chain
from app.api import agent_status, albums, cowork, demo_llm, library, listeners
from app.api.errors import answer_invalid_request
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
    # Se leen en cada vuelta: acá, solo para que un valor inválido se note al arrancar y no en el primer pedido.
    hard_stops()
    configured_chain()
    is_name_control_enabled()
    app.state.skill_router = create_skill_router()
    database_url = os.environ["DATABASE_URL_API"]
    async with create_pool(database_url) as pool, open_agent(database_url) as agent:
        app.state.pool = pool
        app.state.agent = agent
        yield


app = FastAPI(title="Blue Journey", lifespan=lifespan)
app.include_router(listeners.router)
app.include_router(albums.router)
app.include_router(library.router)
app.include_router(agent_status.router)
app.include_router(cowork.router)
app.include_router(demo_llm.router)
# Starlette tipa `add_exception_handler` con `Exception` base; cada handler solo recibe la subclase registrada.
app.add_exception_handler(RequestValidationError, cast(ExceptionHandler, answer_invalid_request))
app.add_exception_handler(McpDisabled, cast(ExceptionHandler, cowork.answer_mcp_disabled))
app.add_exception_handler(ProposalRejected, cast(ExceptionHandler, cowork.answer_rejection))


@app.get("/health")
async def health() -> Health:
    return Health()

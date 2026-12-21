import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import albums, listeners
from app.api.database import create_pool
from app.contracts.health import Health


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with create_pool(os.environ["DATABASE_URL_API"]) as pool:
        app.state.pool = pool
        yield


app = FastAPI(title="Blue Journey", lifespan=lifespan)
app.include_router(listeners.router)
app.include_router(albums.router)


@app.get("/health")
async def health() -> Health:
    return Health()

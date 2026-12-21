from fastapi import APIRouter

from app.api.current_listener import CurrentListener
from app.api.database import Database
from app.contracts.library import LibraryDocument
from app.library import read_library

router = APIRouter()


@router.get("/api/library")
async def get_library(database: Database, listener_id: CurrentListener) -> LibraryDocument:
    return await read_library(database, listener_id)

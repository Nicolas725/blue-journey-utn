from fastapi import APIRouter

from app.api.database import Database
from app.contracts.listeners import Listener, ListenersResponse

router = APIRouter()


@router.get("/api/listeners")
async def list_listeners(database: Database) -> ListenersResponse:
    rows = await (await database.execute("SELECT id, display_name FROM listeners ORDER BY id")).fetchall()
    return ListenersResponse(listeners=[Listener(**row) for row in rows])

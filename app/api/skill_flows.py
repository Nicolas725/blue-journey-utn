"""El punto donde la vuelta pasa de la skill elegida a su flujo."""

from app.api.errors import api_error
from app.api.skills import LoadedSkill
from app.api.turn import Turn
from app.contracts.cowork import IntentResponse


async def run_skill_flow(turn: Turn, loaded: LoadedSkill) -> IntentResponse:
    """Resuelve la vuelta con la skill ya cargada y auditada. Cada ticket reemplaza el `501` de la suya."""
    raise api_error(
        501, "skill_not_implemented", "Entendí tu pedido, pero todavía no aprendí a resolverlo.", turn.trace_id
    )

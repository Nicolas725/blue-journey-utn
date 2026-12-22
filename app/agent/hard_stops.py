"""Los límites de cada vuelta (ADR 0003). Son globales y salen del entorno, no de cada skill."""

import os

from pydantic import BaseModel, PositiveFloat, PositiveInt


class HardStops(BaseModel):
    """Cada campo se configura con la variable del mismo nombre, en mayúsculas."""

    # La inicial y una corrección. Rotar de proveedor es parte de la misma llamada.
    max_llm_calls: PositiveInt = 2
    # Por proveedor: al vencerse, se rota al siguiente.
    llm_timeout_seconds: PositiveFloat = 20
    # Toda la vuelta: las llamadas al LLM, las rotaciones y las lecturas.
    turn_timeout_seconds: PositiveFloat = 60
    # Incluye los tokens de razonamiento.
    max_output_tokens: PositiveInt = 1500
    max_candidates: PositiveInt = 8


def hard_stops() -> HardStops:
    """Una variable vacía cuenta como ausente. Con un valor inválido lanza `ValidationError`."""
    configured = {name: os.environ.get(name.upper()) for name in HardStops.model_fields}
    return HardStops(**{name: value for name, value in configured.items() if value})

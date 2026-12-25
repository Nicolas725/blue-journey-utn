"""Los proveedores de la `FALLBACK_CHAIN`: dónde están, con qué modelo y qué acepta cada uno."""

import os
from dataclasses import dataclass
from typing import Any

DEFAULT_CHAIN = "groq,openrouter,huggingface,ollama"


@dataclass(frozen=True)
class Provider:
    """Todos hablan la API de OpenAI, pero no aceptan las mismas opciones (docs/contratos/errores-y-auditoria.md §9)."""

    name: str
    # Prefijo de `<PREFIJO>_BASE_URL` y `<PREFIJO>_MODEL`.
    prefix: str
    default_base_url: str
    default_model: str
    # Variable con la clave. `None`: no necesita.
    key_variable: str | None = None
    output_tokens_parameter: str = "max_tokens"
    # `True`: sus headers `x-ratelimit-*` cuentan los pedidos por día y los tokens por minuto.
    groq_limits: bool = False
    # Los tokens de razonamiento salen del mismo límite que la respuesta: con más esfuerzo, el JSON se corta.
    options: dict[str, Any] | None = None

    @property
    def base_url(self) -> str:
        return os.environ.get(f"{self.prefix}_BASE_URL") or self.default_base_url

    @property
    def model(self) -> str:
        return os.environ.get(f"{self.prefix}_MODEL") or self.default_model

    @property
    def api_key(self) -> str | None:
        """La clave, o `None` si falta configurarla. El SDK exige una aunque el proveedor no la use."""
        return (os.environ.get(self.key_variable) or None) if self.key_variable else "unused"


PROVIDERS = {
    provider.name: provider
    for provider in [
        Provider(
            name="groq",
            prefix="GROQ",
            default_base_url="https://api.groq.com/openai/v1",
            default_model="openai/gpt-oss-20b",
            key_variable="GROQ_API_KEY",
            output_tokens_parameter="max_completion_tokens",
            groq_limits=True,
            options={"reasoning_effort": "low"},
        ),
        Provider(
            name="openrouter",
            prefix="OPENROUTER",
            default_base_url="https://openrouter.ai/api/v1",
            default_model="nvidia/nemotron-3.5-super-vl:free",
            key_variable="OPENROUTER_API_KEY",
            # OpenRouter no documenta `reasoning_effort`: el razonamiento se apaga con su propio objeto.
            options={"reasoning": {"enabled": False}},
        ),
        Provider(
            name="huggingface",
            prefix="HF",
            default_base_url="https://router.huggingface.co/v1",
            default_model="openai/gpt-oss-20b:cheapest",
            key_variable="HF_TOKEN",
            options={"reasoning_effort": "low"},
        ),
        Provider(
            name="ollama",
            prefix="OLLAMA",
            default_base_url="http://localhost:11434/v1",
            default_model="qwen3:4b",
            # En CPU, razonar se lleva todo el tiempo de la llamada.
            options={"reasoning_effort": "none"},
        ),
        # Los dos de `app.api.demo_llm`: con `DEMO_MODE=0` contestan 404.
        Provider(
            name="mock429",
            prefix="MOCK429",
            default_base_url="http://127.0.0.1:8000/mock-llm/v1",
            default_model="mock",
        ),
        Provider(
            name="mockslow",
            prefix="MOCKSLOW",
            default_base_url="http://127.0.0.1:8000/mock-slow/v1",
            default_model="mock",
        ),
    ]
}


def configured_chain() -> list[Provider]:
    """La `FALLBACK_CHAIN`, en orden. Un nombre desconocido es un error de tipeo: lanza `ValueError`."""
    names = [name.strip() for name in (os.environ.get("FALLBACK_CHAIN") or DEFAULT_CHAIN).split(",")]
    if unknown := [name for name in names if name not in PROVIDERS]:
        raise ValueError(f"FALLBACK_CHAIN tiene proveedores desconocidos: {unknown}. Los que hay: {[*PROVIDERS]}")
    return [PROVIDERS[name] for name in names]

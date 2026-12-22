"""El cliente LLM: un pedido, una salida estructurada. Todo lo que se sabe del proveedor está acá."""

import logging
import os

from openai import AsyncOpenAI, OpenAIError

from app.contracts.agent_output import AgentOutput

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 20
MAX_OUTPUT_TOKENS = 1500


class LlmUnavailable(Exception):
    """Ningún proveedor pudo contestar. `app.api.skill_flows` la convierte en `503 llm_unavailable`."""


async def ask_llm(system: str, user: str, *, temperature: float, output_model: type[AgentOutput]) -> str:
    """Hace una sola llamada y devuelve el JSON tal como lo escribió el modelo: quien llama lo valida."""
    try:
        async with AsyncOpenAI(
            base_url=os.environ.get("GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
            api_key=os.environ.get("GROQ_API_KEY", ""),
            timeout=TIMEOUT_SECONDS,
            max_retries=0,
        ) as client:
            completion = await client.chat.completions.create(
                model=os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b"),
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                temperature=temperature,
                # Los tokens de razonamiento salen de los mismos `MAX_OUTPUT_TOKENS`: con más esfuerzo, el JSON se corta.
                reasoning_effort="low",
                max_completion_tokens=MAX_OUTPUT_TOKENS,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": output_model.__name__,
                        "strict": True,
                        "schema": output_model.model_json_schema(),
                    },
                },
            )
    except OpenAIError as error:
        # Solo el tipo y el código: el mensaje del proveedor puede traer datos de la cuenta.
        logger.warning(
            "El proveedor LLM no contestó: %s (HTTP %s)", type(error).__name__, getattr(error, "status_code", "—")
        )
        raise LlmUnavailable from error
    [choice] = completion.choices
    if completion.usage:
        logger.info(
            "El proveedor LLM contestó: %s tokens de entrada, %s de salida, finish_reason=%s",
            completion.usage.prompt_tokens,
            completion.usage.completion_tokens,
            choice.finish_reason,
        )
    return choice.message.content or ""

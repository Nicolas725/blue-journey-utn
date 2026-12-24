"""El cliente LLM: un pedido, una salida estructurada, y la rotación por la `FALLBACK_CHAIN` si un proveedor falla."""

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from openai import APIConnectionError, APIStatusError, AsyncOpenAI
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam
from openai.types.shared_params import ResponseFormatJSONObject, ResponseFormatJSONSchema

from app.agent.hard_stops import HardStops, hard_stops
from app.agent.providers import Provider, configured_chain
from app.contracts.agent_output import AgentOutput

logger = logging.getLogger(__name__)

Cause = Literal["rate_limit", "timeout", "connection", "server_error", "error_in_body", "configuration"]
# `Turn.record`, con la skill ya puesta.
Record = Callable[..., Awaitable[None]]


class LlmUnavailable(Exception):
    """Ningún proveedor pudo contestar. `app.api.skill_flows` la convierte en `503 llm_unavailable`."""


class ProviderFailed(Exception):
    """Nunca lleva el mensaje del proveedor: puede traer datos de la cuenta."""

    def __init__(self, cause: Cause, status: int | None = None) -> None:
        super().__init__(cause)
        self.cause = cause
        self.status = status


async def ask_llm(
    system: str, user: str, *, temperature: float, output_model: type[AgentOutput], record: Record
) -> str:
    """Hace una sola llamada y devuelve el JSON tal como lo escribió el modelo: quien llama lo valida.

    Si un proveedor falla, pasa enseguida al siguiente y lo registra. Rotar no cuenta como otra llamada.
    """
    chain = configured_chain()
    # Alcanza con una clave: el que no la tiene no participa, y no es una falla.
    ready = [provider for provider in chain if provider.api_key]
    messages: list[ChatCompletionMessageParam] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    attempts: list[dict[str, Any]] = []
    for provider, following in zip(ready, [*ready[1:], None], strict=False):
        try:
            return await call_provider(provider, messages, temperature, output_model, hard_stops())
        except ProviderFailed as failure:
            attempts.append({"provider": provider.name, "cause": failure.cause, "status": failure.status})
            if failure.cause == "configuration":
                # Con otro proveedor el error quedaría tapado, y se repetiría en cada vuelta.
                logger.error("Revisá la configuración de %s: contestó HTTP %s", provider.name, failure.status)
                break
            if following:
                detail = {
                    "failed_provider": provider.name,
                    "next_provider": following.name,
                    "cause": failure.cause,
                    "status": failure.status,
                }
                await record("LLM_FALLBACK", detail=detail)
    misconfigured = bool(attempts) and attempts[-1]["cause"] == "configuration"
    await record(
        "LLM_UNAVAILABLE",
        detail={
            "reason": "configuration_error" if misconfigured else "chain_exhausted",
            "attempts": attempts,
            "without_key": [provider.name for provider in chain if provider not in ready],
        },
    )
    raise LlmUnavailable


async def call_provider(
    provider: Provider,
    messages: list[ChatCompletionMessageParam],
    temperature: float,
    output_model: type[AgentOutput],
    limits: HardStops,
) -> str:
    try:
        # El límite va acá y no en el cliente: el del SDK cuenta cada lectura por separado, no la llamada entera.
        async with (
            asyncio.timeout(limits.llm_timeout_seconds),
            AsyncOpenAI(
                base_url=provider.base_url, api_key=provider.api_key, timeout=None, max_retries=0
            ) as client,
        ):
            extra_body: dict[str, Any] = {
                provider.output_tokens_parameter: limits.max_output_tokens,
                **(provider.options or {}),
            }
            completion = await client.chat.completions.create(
                model=provider.model,
                messages=messages,
                temperature=temperature,
                response_format=response_format(output_model, strict=provider.strict_schema),
                extra_body=extra_body,
            )
    except TimeoutError:
        raise ProviderFailed("timeout") from None
    except APIConnectionError:
        raise ProviderFailed("connection") from None
    except APIStatusError as error:
        raise ProviderFailed(cause_of(error.status_code), error.status_code) from None
    except json.JSONDecodeError:
        raise ProviderFailed("error_in_body", 200) from None
    return content_of(completion, provider)


def cause_of(status: int) -> Cause:
    if status in (413, 429):  # Groq contesta 413 si un solo pedido pasa los tokens por minuto de la cuenta.
        return "rate_limit"
    if status == 408:
        return "timeout"
    return "server_error" if status >= 500 else "configuration"


def content_of(completion: ChatCompletion, provider: Provider) -> str:
    """El texto de la respuesta. OpenRouter puede contestar `200` con un `error`, arriba de todo o en la opción."""
    choices = getattr(completion, "choices", None)
    if not choices or getattr(completion, "error", None) or getattr(choices[0], "error", None):
        raise ProviderFailed("error_in_body", 200)
    if completion.usage:
        logger.info(
            "Contestó %s: %s tokens de entrada, %s de salida, finish_reason=%s",
            provider.name,
            completion.usage.prompt_tokens,
            completion.usage.completion_tokens,
            choices[0].finish_reason,
        )
    return choices[0].message.content or ""


def response_format(
    output_model: type[AgentOutput], *, strict: bool
) -> ResponseFormatJSONObject | ResponseFormatJSONSchema:
    if not strict:
        return {"type": "json_object"}
    return {
        "type": "json_schema",
        "json_schema": {"name": output_model.__name__, "strict": True, "schema": output_model.model_json_schema()},
    }

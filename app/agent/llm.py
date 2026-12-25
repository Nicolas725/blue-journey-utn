"""El cliente LLM: un pedido, una salida estructurada, y la rotación por la `FALLBACK_CHAIN` si un proveedor falla."""

import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from openai import APIConnectionError, APIStatusError, AsyncOpenAI
from openai.types.chat import ChatCompletion, ChatCompletionMessageParam
from openai.types.shared_params import ResponseFormatJSONSchema

from app.agent.hard_stops import HardStops, hard_stops
from app.agent.llm_diagnostics import (
    Diagnostics,
    did_not_generate,
    failure_from,
    generation_from,
    quota_from,
    token_count,
)
from app.agent.providers import Provider, configured_chain
from app.contracts.agent_output import AgentOutput

logger = logging.getLogger(__name__)

Cause = Literal[
    "rate_limit",
    "timeout",
    "connection",
    "server_error",
    "error_in_body",
    "no_credit",
    "generation_failed",
    "configuration",
]
# `Turn.record`, con la skill ya puesta.
Record = Callable[..., Awaitable[None]]


class LlmUnavailable(Exception):
    """Ningún proveedor pudo contestar. `app.api.skill_flows` la convierte en `503 llm_unavailable`."""


class ProviderFailed(Exception):
    """Nunca lleva el mensaje del proveedor: puede traer datos de la cuenta."""

    def __init__(self, cause: Cause, status: int | None = None, diagnostics: Diagnostics | None = None) -> None:
        super().__init__(cause)
        self.cause = cause
        self.status = status
        self.diagnostics = diagnostics or {}


@dataclass(frozen=True)
class Answer:
    content: str
    # `None`: el proveedor no los informó, o mandó otra cosa que un número.
    input_tokens: int | None
    output_tokens: int | None
    diagnostics: Diagnostics = field(default_factory=dict)


async def ask_llm(
    system: str, user: str, *, temperature: float, output_model: type[AgentOutput], record: Record
) -> str:
    """Hace una sola llamada y devuelve el JSON tal como lo escribió el modelo: quien llama lo valida.

    Si un proveedor falla, pasa enseguida al siguiente. Rotar no cuenta como otra llamada. Registra cada rotación y
    quién contestó.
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
        started = time.monotonic()
        try:
            answer = await call_provider(provider, messages, temperature, output_model, hard_stops())
        except ProviderFailed as failure:
            what_happened = {
                "cause": failure.cause,
                "status": failure.status,
                "diagnostics": {"duration_ms": milliseconds_since(started), **failure.diagnostics},
            }
            attempts.append({"provider": provider.name, **what_happened})
            if failure.cause == "configuration":
                # Con otro proveedor el error quedaría tapado, y se repetiría en cada vuelta.
                logger.error("Revisá la configuración de %s: contestó HTTP %s", provider.name, failure.status)
                break
            if failure.cause == "no_credit":
                # Rota como una cuota agotada, pero alguien tiene que cargar saldo: por eso es un error.
                logger.error("%s se quedó sin saldo: contestó HTTP %s", provider.name, failure.status)
            if following:
                rotation = {"failed_provider": provider.name, "next_provider": following.name}
                await record("LLM_FALLBACK", detail={**rotation, **what_happened})
        else:
            detail = {
                "provider": provider.name,
                "model": provider.model,
                "input_tokens": answer.input_tokens,
                "output_tokens": answer.output_tokens,
                "diagnostics": {"duration_ms": milliseconds_since(started), **answer.diagnostics},
            }
            await record("LLM_ANSWERED", detail=detail)
            return answer.content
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
) -> Answer:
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
            response = await client.chat.completions.with_raw_response.create(
                model=provider.model,
                messages=messages,
                temperature=temperature,
                response_format=response_format(output_model),
                extra_body=extra_body,
            )
        quota = quota_from(response.headers, groq_limits=provider.groq_limits)
        completion = response.parse()
    except TimeoutError:
        raise ProviderFailed("timeout") from None
    except APIConnectionError:
        raise ProviderFailed("connection") from None
    except APIStatusError as error:
        status = error.status_code
        quota = quota_from(error.response.headers, groq_limits=provider.groq_limits)
        raise ProviderFailed(
            cause_of(status, error.body), status, {**quota, **failure_from(status, error.body)}
        ) from None
    except json.JSONDecodeError:
        raise ProviderFailed("error_in_body", 200) from None
    return answer_of(completion, provider, quota)


def milliseconds_since(started: float) -> int:
    return round((time.monotonic() - started) * 1000)


def cause_of(status: int, body: object) -> Cause:
    if did_not_generate(status, body):
        return "generation_failed"
    if status in (413, 429):  # Groq contesta 413 si un solo pedido pasa los tokens por minuto de la cuenta.
        return "rate_limit"
    if status == 408:
        return "timeout"
    if status == 402:
        return "no_credit"
    return "server_error" if status >= 500 else "configuration"


def answer_of(completion: ChatCompletion, provider: Provider, quota: Diagnostics) -> Answer:
    """La respuesta y sus tokens. OpenRouter puede contestar `200` con un `error`, arriba de todo o en la opción."""
    choices = getattr(completion, "choices", None)
    if not choices or getattr(completion, "error", None) or getattr(choices[0], "error", None):
        raise ProviderFailed("error_in_body", 200, quota)
    # El SDK no valida la respuesta: en cualquiera de estos campos puede venir un texto.
    usage = completion.usage
    input_tokens, output_tokens = token_count(usage, "prompt_tokens"), token_count(usage, "completion_tokens")
    generation = generation_from(choices[0].finish_reason, usage)
    if usage:
        logger.info(
            "Contestó %s: %s tokens de entrada, %s de salida, finish_reason=%s",
            provider.name,
            input_tokens,
            output_tokens,
            generation.get("finish_reason"),
        )
    return Answer(
        content=choices[0].message.content or "",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        diagnostics={**generation, **quota},
    )


def response_format(output_model: type[AgentOutput]) -> ResponseFormatJSONSchema:
    return {
        "type": "json_schema",
        "json_schema": {"name": output_model.__name__, "strict": True, "schema": output_model.model_json_schema()},
    }

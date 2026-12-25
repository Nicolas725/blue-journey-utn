"""Lo que un proveedor dice de su cuota y de sus fallas, para los logs y la auditoría (contratos §10).

De lo que manda el proveedor salen números, valores de una lista cerrada y dos textos suyos: el `code` y el `type` del
error. Esos dos se copian tal cual si tienen la forma de `IDENTIFIER`, aunque sean desconocidos: sin ellos no se puede
diagnosticar un `400`. El patrón mira la forma, no el significado. En el mensaje se buscan datos, pero nunca se copia:
puede traer los de la cuenta. Todo es opcional: lo que falta o viene con otra forma no se informa.
"""

import re
from collections.abc import Mapping
from typing import Any

# Los headers de Groq (https://console.groq.com/docs/rate-limits). El nombre del header no dice el período:
# `requests` es siempre por día y `tokens`, siempre por minuto. En otros proveedores puede ser otro.
GROQ_LIMITS = {"requests": "requests_per_day", "tokens": "tokens_per_minute"}

# En el mensaje de un `429` o un `413`: «… on tokens per day (TPD): Limit 200000, Used 199000, Requested 5000».
EXCEEDED_LIMIT = re.compile(
    r"\((?P<limit>RPM|RPD|TPM|TPD)\): Limit (?P<value>\d{1,12})\b"
    r"(?:, Used (?P<used>\d{1,12})\b)?(?:, Requested (?P<requested>\d{1,12})\b)?",
    re.ASCII,
)
LIMIT_NAMES = {
    "RPM": "requests_per_minute",
    "RPD": "requests_per_day",
    "TPM": "tokens_per_minute",
    "TPD": "tokens_per_day",
}
OUTPUT_LIMIT_REACHED = "max completion tokens reached"

COUNT = re.compile(r"\d{1,12}", re.ASCII)
SECONDS = re.compile(r"\d{1,9}(?:\.\d{1,9})?", re.ASCII)
# «2m59.56s», «7.66s», «120ms».
DURATION_PART = re.compile(r"(\d{1,9}(?:\.\d{1,9})?)(ms|d|h|m|s)", re.ASCII)
UNIT_SECONDS = {"d": 86400, "h": 3600, "m": 60, "s": 1, "ms": 0.001}

# De 1 a 5 palabras de 2 a 20 letras minúsculas, unidas con `_`. Sin números ni prefijos de cuentas o claves (`org_…`,
# `gsk_…`).
IDENTIFIER = re.compile(r"(?!(?:org|user|project|key|gsk|sk|hf)_)[a-z]{2,20}(?:_[a-z]{2,20}){0,4}")
FINISH_REASONS = {"stop", "length", "content_filter", "tool_calls", "function_call", "error"}

Diagnostics = dict[str, Any]


def quota_from(headers: Mapping[str, str], *, groq_limits: bool) -> Diagnostics:
    """Cuánto queda según los headers. `groq_limits` dice si el proveedor usa los períodos de Groq."""
    found: Diagnostics = {}
    if groq_limits:
        for kind, name in GROQ_LIMITS.items():
            found[f"{name}_limit"] = count(headers.get(f"x-ratelimit-limit-{kind}"))
            found[f"{name}_remaining"] = count(headers.get(f"x-ratelimit-remaining-{kind}"))
            found[f"{name}_reset_seconds"] = duration(headers.get(f"x-ratelimit-reset-{kind}"))
    retry_after = headers.get("retry-after", "")
    found["retry_after_seconds"] = float(retry_after) if SECONDS.fullmatch(retry_after) else None
    return informed(found)


def failure_from(status: int, body: object) -> Diagnostics:
    """Qué dice el `error` de una respuesta que no es `200`."""
    if not isinstance(body, dict):
        return {}
    message = body.get("message")
    message = message if isinstance(message, str) else ""
    found: Diagnostics = {"error_code": identifier(body.get("code")), "error_type": identifier(body.get("type"))}
    if did_not_generate(status, body):
        found["output_limit_reached"] = OUTPUT_LIMIT_REACHED in message.lower()
    if status in (413, 429) and (exceeded := EXCEEDED_LIMIT.search(message)):
        found["exceeded_limit"] = LIMIT_NAMES[exceeded["limit"]]
        found["exceeded_limit_value"] = count(exceeded["value"])
        found["exceeded_limit_used"] = count(exceeded["used"])
        found["exceeded_limit_requested"] = count(exceeded["requested"])
    return informed(found)


def did_not_generate(status: int, body: object) -> bool:
    """El modelo no logró escribir el formato pedido. El pedido está bien: otro proveedor puede contestarlo."""
    return status == 400 and isinstance(body, dict) and body.get("code") == "json_validate_failed"


def generation_from(finish_reason: object, usage: object) -> Diagnostics:
    """Cómo terminó una respuesta. Los tokens de razonamiento ya están contados entre los de salida."""
    details = getattr(usage, "completion_tokens_details", None)
    return informed(
        {
            "finish_reason": finish_reason if str(finish_reason) in FINISH_REASONS else None,
            "reasoning_tokens": token_count(details, "reasoning_tokens"),
        }
    )


def token_count(usage: object, name: str) -> int | None:
    value = getattr(usage, name, None)
    return value if type(value) is int else None


def count(text: str | None) -> int | None:
    return int(text) if text and COUNT.fullmatch(text) else None


def duration(text: str | None) -> float | None:
    """Los segundos de una duración como «2m59.56s»."""
    parts = DURATION_PART.findall(text or "")
    if not parts or "".join(number + unit for number, unit in parts) != text:
        return None
    return round(sum(float(number) * UNIT_SECONDS[unit] for number, unit in parts), 3)


def identifier(value: object) -> str | None:
    return value if isinstance(value, str) and IDENTIFIER.fullmatch(value) else None


def informed(found: Diagnostics) -> Diagnostics:
    return {name: value for name, value in found.items() if value is not None}

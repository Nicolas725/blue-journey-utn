"""La cadena de proveedores LLM en la frontera HTTP: cada proveedor es un stub alcanzado por HTTP real."""

import asyncio
import json
import logging
import os
import socket
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from functools import partial
from threading import Thread
from typing import Any

import httpx
import psycopg
import pytest
import uvicorn
from fastapi.testclient import TestClient

import database_rows
from app.api import turn
from app.api.main import app
from database_rows import domain_data
from llm_stub import LlmStub, running_llm_stub
from proof_4_traceability_fallback import without_diagnostics

pytestmark = pytest.mark.usefixtures("mcp_url")

KEYS = {"openrouter": "OPENROUTER_API_KEY", "huggingface": "HF_TOKEN"}
BASE_URLS = {"openrouter": "OPENROUTER_BASE_URL", "huggingface": "HF_BASE_URL", "ollama": "OLLAMA_BASE_URL"}
RATE_LIMIT = {"error": {"message": "Rate limit for org_secreta", "type": "rate_limit_exceeded"}}

# Así contesta Groq si lo que escribió el modelo no cumple el esquema, o se cortó antes de terminar.
NOT_GENERATED = {
    "error": {
        "message": "Failed to validate JSON. Please adjust your prompt. See 'failed_generation' for more details.",
        "type": "invalid_request_error",
        "code": "json_validate_failed",
        "failed_generation": '{"abstention": null, "recommendations": [{"album_id": "a-lo',
    }
}


@pytest.fixture
def providers(monkeypatch: pytest.MonkeyPatch, llm: LlmStub) -> Iterator[dict[str, LlmStub]]:
    """Los 4 proveedores configurados, con la cadena por defecto."""
    monkeypatch.delenv("FALLBACK_CHAIN")
    with ExitStack() as stubs:
        running = {"groq": llm}
        for name, variable in BASE_URLS.items():
            running[name] = stubs.enter_context(running_llm_stub())
            monkeypatch.setenv(variable, running[name].base_url)
        for name, variable in KEYS.items():
            monkeypatch.setenv(variable, f"{name}-key")
        yield running


RECOMMEND = {
    "selected_ids": ["kind-of-blue-1959"],
    "current_view": "album_detail",
    "human_intent": "recomendame discos parecidos a este",
    "constraints": {"max_recommendations": 3},
}


def ask(api: httpx.Client, **change: Any) -> httpx.Response:
    return api.post("/cowork/intent", headers={"X-Listener-Id": "ariel"}, json=RECOMMEND | change)


PICK = {
    "abstention": None,
    "recommendations": [{"album_id": "a-love-supreme-1965", "explanation": "Coltrane toca el saxo tenor en los dos."}],
}


def audit_after_skill(admin: psycopg.Connection, *, with_llm_answers: bool = False) -> list[tuple[str, Any]]:
    """Sin los `diagnostics`, que traen la duración: tienen sus propios tests."""
    rows = database_rows.audit_after_skill(admin, "stage, detail", with_llm_answers=with_llm_answers)
    return [(stage, without_diagnostics(detail)) for stage, detail in rows]


full_audit_after_skill = partial(audit_after_skill, with_llm_answers=True)


DELIVERED = ("RECOMMENDATIONS_DELIVERED", {"album_ids": ["a-love-supreme-1965"]})


# ---------- Rotar ----------


@pytest.mark.parametrize(
    ("status", "body", "cause"),
    [
        pytest.param(429, RATE_LIMIT, "rate_limit", id="429"),
        # Así contesta Groq cuando un solo pedido pasa los tokens por minuto de la cuenta.
        pytest.param(413, RATE_LIMIT, "rate_limit", id="413"),
        # El modelo no logró escribir el formato pedido: otro puede.
        pytest.param(400, NOT_GENERATED, "generation_failed", id="400 without a valid json"),
        pytest.param(500, {"error": {"message": "boom"}}, "server_error", id="500"),
        pytest.param(503, {"error": {"message": "overloaded"}}, "server_error", id="503"),
        # OpenRouter puede fallar después de haber aceptado el pedido: el error viaja en un 200.
        pytest.param(200, {"error": {"code": 502, "message": "upstream"}}, "error_in_body", id="200 with an error"),
        pytest.param(
            200,
            {
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "error",
                        "message": {"role": "assistant", "content": '{"abstention": null'},
                        "error": {"code": 502, "message": "upstream"},
                    }
                ]
            },
            "error_in_body",
            id="200 with an error next to partial content",
        ),
        pytest.param(200, "<html>Sign in to the hotel wifi</html>", "error_in_body", id="200 without json"),
    ],
)
def test_a_failing_provider_is_replaced_at_once_by_the_next_one(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], status: int, body: Any, cause: str
) -> None:
    providers["groq"].responds(status, body)
    providers["openrouter"].answers(PICK)

    response = ask(api)

    assert response.status_code == 200
    assert response.json()["recommendations"][0]["album_id"] == "a-love-supreme-1965"
    # Sin reintentos: un pedido a cada uno.
    assert [len(stub.requests) for stub in providers.values()] == [1, 1, 0, 0]
    assert audit_after_skill(admin) == [
        ("LLM_FALLBACK", {"failed_provider": "groq", "next_provider": "openrouter", "cause": cause, "status": status}),
        DELIVERED,
    ]


def test_a_provider_that_takes_too_long_is_replaced(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "0.3")
    providers["groq"].answers(PICK, after_seconds=1)
    providers["openrouter"].answers(PICK)

    response = ask(api)

    assert response.status_code == 200
    [fallback, delivered] = audit_after_skill(admin)
    assert (fallback[1]["cause"], fallback[1]["status"], delivered) == ("timeout", None, DELIVERED)


def test_a_provider_that_is_down_is_replaced(
    api: TestClient,
    admin: psycopg.Connection,
    providers: dict[str, LlmStub],
    monkeypatch: pytest.MonkeyPatch,
    stopped_mcp_url: str,
) -> None:
    monkeypatch.setenv("GROQ_BASE_URL", stopped_mcp_url)
    providers["openrouter"].answers(PICK)

    assert ask(api).status_code == 200
    [fallback, _] = audit_after_skill(admin)
    assert (fallback[1]["cause"], fallback[1]["status"]) == ("connection", None)


def test_the_default_chain_ends_in_ollama_and_each_provider_gets_only_what_it_accepts(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub]
) -> None:
    for name in ["groq", "openrouter", "huggingface"]:
        providers[name].responds(429, RATE_LIMIT)
    providers["ollama"].answers(PICK)

    assert ask(api).status_code == 200

    rotations = [(detail["failed_provider"], detail["next_provider"]) for _, detail in audit_after_skill(admin)[:-1]]
    assert rotations == [("groq", "openrouter"), ("openrouter", "huggingface"), ("huggingface", "ollama")]
    assert [stub.authorizations for stub in providers.values()] == [
        ["Bearer stub-key"], ["Bearer openrouter-key"], ["Bearer huggingface-key"], ["Bearer unused"]
    ]
    options = {
        name: {
            key: value["type"] if key == "response_format" else value
            for key, value in stub.requests[0].items()
            if key not in ("messages", "temperature")
        }
        for name, stub in providers.items()
    }
    assert options == {
        "groq": {
            "model": "openai/gpt-oss-20b",
            "response_format": "json_schema",
            "max_completion_tokens": 1500,
            "reasoning_effort": "low",
        },
        "openrouter": {
            "model": "nvidia/nemotron-3.5-super-vl:free",
            "response_format": "json_schema",
            "max_tokens": 1500,
            "reasoning": {"enabled": False},
        },
        "huggingface": {
            "model": "openai/gpt-oss-20b:cheapest",
            "response_format": "json_schema",
            "max_tokens": 1500,
            "reasoning_effort": "low",
        },
        "ollama": {
            "model": "qwen3:4b",
            "response_format": "json_schema",
            "max_tokens": 1500,
            "reasoning_effort": "none",
        },
    }
    messages = [stub.requests[0]["messages"] for stub in providers.values()]
    assert messages == [messages[0]] * 4


def test_the_chain_the_models_and_the_output_limit_come_from_the_environment(
    api: TestClient, providers: dict[str, LlmStub], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FALLBACK_CHAIN", "ollama, groq")
    monkeypatch.setenv("OLLAMA_MODEL", "granite4:3b")
    monkeypatch.setenv("MAX_OUTPUT_TOKENS", "900")
    providers["ollama"].responds(500, {"error": {"message": "boom"}})
    providers["groq"].answers(PICK)

    assert ask(api).status_code == 200

    assert [len(stub.requests) for stub in providers.values()] == [1, 0, 0, 1]
    [request] = providers["ollama"].requests
    assert (request["model"], request["max_tokens"]) == ("granite4:3b", 900)


def test_a_provider_without_a_key_does_not_take_part(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Vacía, como la deja `docker compose` cuando no está en `.env`.
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.delenv("HF_TOKEN")
    providers["groq"].responds(429, RATE_LIMIT)
    providers["ollama"].answers(PICK)

    assert ask(api).status_code == 200

    [fallback, _] = audit_after_skill(admin)
    assert (fallback[1]["failed_provider"], fallback[1]["next_provider"]) == ("groq", "ollama")
    assert [len(stub.requests) for stub in providers.values()] == [1, 0, 0, 1]


INVENTED = {"abstention": None, "recommendations": [{"album_id": "thriller-1982", "explanation": "Suena parecido."}]}


def test_rotating_does_not_use_up_the_correction(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub]
) -> None:
    providers["groq"].responds(429, RATE_LIMIT)
    providers["openrouter"].answers(INVENTED)
    providers["groq"].responds(429, RATE_LIMIT)
    providers["openrouter"].answers(PICK)

    assert ask(api).json()["response_type"] == "recommendations"

    stages = [stage for stage, _ in audit_after_skill(admin)]
    assert stages == ["LLM_FALLBACK", "VALIDATION_FAILED", "LLM_FALLBACK", "RECOMMENDATIONS_DELIVERED"]
    correction = json.loads(providers["openrouter"].requests[1]["messages"][1]["content"])["correction"]
    assert "thriller-1982" in correction["rejected_answer"]


def test_the_number_of_calls_comes_from_the_environment(
    api: TestClient, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MAX_LLM_CALLS", "1")
    llm.answers(INVENTED)
    llm.answers(PICK)

    assert ask(api).json()["reason"] == "validation_failed"
    assert len(llm.requests) == 1


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("FALLBACK_CHAIN", "grok,ollama"),
        ("TURN_TIMEOUT_SECONDS", "sesenta"),
        ("MAX_CANDIDATES", "0"),
        ("NAME_CONTROL_ENABLED", "quizás"),
    ],
)
def test_an_invalid_setting_stops_the_api_at_startup(
    monkeypatch: pytest.MonkeyPatch, variable: str, value: str
) -> None:
    monkeypatch.setenv(variable, value)

    # El error dice cuál es: un Hard Stop, con el nombre del campo, en minúsculas.
    with pytest.raises(ValueError, match=f"(?i){variable}"):
        with TestClient(app):
            pass


def test_the_candidate_limit_comes_from_the_environment(
    api: TestClient, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MAX_CANDIDATES", "2")
    llm.answers(PICK)

    ask(api)

    assert len(json.loads(llm.requests[0]["messages"][1]["content"])["candidates"]) == 2


# ---------- Quién contestó ----------


def answered(provider: str, model: str, input_tokens: int | None, output_tokens: int | None) -> tuple[str, Any]:
    detail = {"provider": provider, "model": model, "input_tokens": input_tokens, "output_tokens": output_tokens}
    return "LLM_ANSWERED", detail


def test_the_audit_says_which_provider_answered_and_how_many_tokens_it_used(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub]
) -> None:
    providers["groq"].responds(429, RATE_LIMIT)
    providers["openrouter"].answers(PICK, tokens=(1830, 212))

    trace_id = ask(api).json()["trace_id"]

    assert full_audit_after_skill(admin) == [
        (
            "LLM_FALLBACK",
            {"failed_provider": "groq", "next_provider": "openrouter", "cause": "rate_limit", "status": 429},
        ),
        answered("openrouter", "nvidia/nemotron-3.5-super-vl:free", 1830, 212),
        DELIVERED,
    ]
    who = admin.execute("SELECT trace_id::text, listener_id, skill FROM audit_log WHERE stage = 'LLM_ANSWERED'")
    assert who.fetchall() == [(trace_id, "ariel", "recommend_albums")]


CHANGE = {"abstention": None, "human_summary": "Un cambio en tu Biblioteca personal."}


@pytest.mark.parametrize(
    ("skill", "request_change", "output"),
    [
        pytest.param("recommend_albums", {}, PICK, id="recommend"),
        pytest.param(
            "add_to_library",
            {"selected_ids": ["a-love-supreme-1965"], "human_intent": "agregá este"},
            CHANGE | {"album_ids": ["a-love-supreme-1965"]},
            id="add",
        ),
        pytest.param(
            "remove_from_library",
            {"selected_ids": ["folk-singer-1964"], "human_intent": "quitá este"},
            CHANGE | {"album_ids": ["folk-singer-1964"]},
            id="remove",
        ),
    ],
)
def test_every_answer_is_audited_with_any_skill_and_also_in_the_correction(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, skill: str, request_change: dict[str, Any], output: Any
) -> None:
    llm.answers("esto no es JSON", tokens=(900, 40))
    llm.answers(output, tokens=(1000, 120))

    assert ask(api, **request_change).status_code == 200

    [first, failed, second, _] = full_audit_after_skill(admin)
    assert first == answered("groq", "openai/gpt-oss-20b", 900, 40)
    assert failed[0] == "VALIDATION_FAILED"
    assert second == answered("groq", "openai/gpt-oss-20b", 1000, 120)
    skills = admin.execute("SELECT DISTINCT skill FROM audit_log WHERE stage = 'LLM_ANSWERED'").fetchall()
    assert skills == [(skill,)]


def test_an_answer_without_token_counts_is_audited_too(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-120b")
    llm.answers(PICK, tokens=None)

    assert ask(api).status_code == 200

    assert full_audit_after_skill(admin) == [answered("groq", "openai/gpt-oss-120b", None, None), DELIVERED]


# ---------- Diagnóstico: cuota y fallas ----------

GROQ_HEADERS = {
    "x-ratelimit-limit-requests": "1000",
    "x-ratelimit-remaining-requests": "987",
    "x-ratelimit-reset-requests": "18m43.2s",
    "x-ratelimit-limit-tokens": "8000",
    "x-ratelimit-remaining-tokens": "4321",
    "x-ratelimit-reset-tokens": "27.592s",
}
GROQ_QUOTA = {
    "requests_per_day_limit": 1000,
    "requests_per_day_remaining": 987,
    "requests_per_day_reset_seconds": 1123.2,
    "tokens_per_minute_limit": 8000,
    "tokens_per_minute_remaining": 4321,
    "tokens_per_minute_reset_seconds": 27.592,
}


def diagnostics(admin: psycopg.Connection) -> list[dict[str, Any]]:
    """Los de cada llamada a un proveedor, en orden y sin la duración, que cambia en cada corrida."""
    rows = admin.execute(
        "SELECT detail -> 'diagnostics' FROM audit_log WHERE stage IN ('LLM_ANSWERED', 'LLM_FALLBACK') ORDER BY id"
    )
    found = [detail for (detail,) in rows]
    for detail in found:
        assert 0 <= detail.pop("duration_ms") < 20_000
    return found


def test_an_answer_says_how_it_ended_and_how_much_quota_is_left(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, caplog: pytest.LogCaptureFixture
) -> None:
    llm.answers(PICK, reasoning_tokens=57, headers=GROQ_HEADERS)

    assert ask(api).status_code == 200

    assert diagnostics(admin) == [{"finish_reason": "stop", "reasoning_tokens": 57, **GROQ_QUOTA}]
    [logged] = [json.loads(line) for line in caplog.messages if '"stage":"LLM_ANSWERED"' in line]
    assert logged["detail"]["diagnostics"]["requests_per_day_remaining"] == 987


@pytest.mark.parametrize(
    ("status", "limit", "exceeded"),
    [
        pytest.param(
            429,
            "tokens per day (TPD): Limit 200000, Used 198500, Requested 4900. Please try again in 24m28.8s.",
            {
                "exceeded_limit": "tokens_per_day",
                "exceeded_limit_value": 200000,
                "exceeded_limit_used": 198500,
                "exceeded_limit_requested": 4900,
            },
            id="tokens per day",
        ),
        pytest.param(
            429,
            "requests per minute (RPM): Limit 30, Used 30, Requested 1. Please try again in 2s.",
            {
                "exceeded_limit": "requests_per_minute",
                "exceeded_limit_value": 30,
                "exceeded_limit_used": 30,
                "exceeded_limit_requested": 1,
            },
            id="requests per minute",
        ),
        pytest.param(
            413,
            "tokens per minute (TPM): Limit 8000, Requested 9100, please reduce your message size.",
            {
                "exceeded_limit": "tokens_per_minute",
                "exceeded_limit_value": 8000,
                "exceeded_limit_requested": 9100,
            },
            id="a single request over the tokens per minute",
        ),
        pytest.param(429, "tokens per week (TPW): Limit 5, Used 5, Requested 5.", {}, id="an unknown limit"),
    ],
)
def test_a_rate_limit_says_which_one_was_exceeded(
    api: TestClient,
    admin: psycopg.Connection,
    providers: dict[str, LlmStub],
    status: int,
    limit: str,
    exceeded: dict[str, Any],
) -> None:
    message = f"Rate limit reached for model `openai/gpt-oss-20b` in organization `org_secreta` on {limit}"
    error = {"message": message, "type": "tokens", "code": "rate_limit_exceeded"}
    providers["groq"].responds(status, {"error": error}, headers=GROQ_HEADERS | {"retry-after": "1468"})
    providers["openrouter"].answers(PICK)

    assert ask(api).status_code == 200

    said = {"error_code": "rate_limit_exceeded", "error_type": "tokens", "retry_after_seconds": 1468}
    assert diagnostics(admin)[0] == {**GROQ_QUOTA, **said, **exceeded}


@pytest.mark.parametrize(
    ("message", "reached"),
    [
        (NOT_GENERATED["error"]["message"], False),
        ("Failed to generate JSON: max completion tokens reached before generating a valid document.", True),
    ],
)
def test_a_failed_generation_says_if_it_ran_out_of_output_tokens(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, message: str, reached: bool
) -> None:
    llm.responds(400, {"error": NOT_GENERATED["error"] | {"message": message}}, headers=GROQ_HEADERS)

    assert ask(api).status_code == 503

    [(unavailable,)] = admin.execute("SELECT detail FROM audit_log WHERE stage = 'LLM_UNAVAILABLE'").fetchall()
    [attempt] = unavailable["attempts"]
    assert (unavailable["reason"], attempt["cause"]) == ("chain_exhausted", "generation_failed")
    del attempt["diagnostics"]["duration_ms"]
    assert attempt["diagnostics"] == {
        "error_code": "json_validate_failed",
        "error_type": "invalid_request_error",
        "output_limit_reached": reached,
        **GROQ_QUOTA,
    }


@pytest.mark.parametrize(
    "usage",
    [
        "org_secreta",
        {
            "prompt_tokens": "org_secreta",
            "completion_tokens": "gsk_secreta",
            "completion_tokens_details": {"reasoning_tokens": "org_secreta"},
        },
    ],
)
def test_text_in_the_place_of_the_tokens_or_the_finish_reason_is_left_out(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, caplog: pytest.LogCaptureFixture, usage: Any
) -> None:
    choice = {"index": 0, "finish_reason": "gsk_secreta", "message": {"role": "assistant", "content": json.dumps(PICK)}}
    llm.responds(200, {"choices": [choice], "usage": usage})

    assert ask(api).status_code == 200

    assert full_audit_after_skill(admin) == [answered("groq", "openai/gpt-oss-20b", None, None), DELIVERED]
    assert diagnostics(admin) == [{}]
    assert "secreta" not in caplog.text


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        # Uno que nadie previó: sin él no se sabe por qué Groq rechazó el pedido.
        ("reasoning_effort_not_supported", True),
        # El patrón mira la forma, no el significado.
        ("una_frase_del_proveedor", True),
        ("x", False),
        ("a_b", False),
        ("palabra" * 3, False),
        ("una_frase_de_mas_de_cinco", False),
        ("Invalid_request", False),
        ("invalid request", False),
        ("invalid-request", False),
        ("model_v2", False),
        ("error_\n", False),
        ("org_secreta", False),
        ("user_secreta", False),
        ("project_secreta", False),
        ("key_secreta", False),
        ("gsk_secreta", False),
        ("sk_secreta", False),
        ("hf_secreta", False),
    ],
)
def test_the_code_and_the_type_of_an_error_are_copied_only_with_the_shape_of_an_identifier(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, text: str, kept: bool
) -> None:
    llm.responds(400, {"error": {"message": "Bad request", "code": text, "type": text}})

    assert ask(api).status_code == 503

    [(attempt,)] = admin.execute("SELECT detail #> '{attempts,0}' FROM audit_log WHERE stage = 'LLM_UNAVAILABLE'")
    del attempt["diagnostics"]["duration_ms"]
    assert attempt["cause"] == "configuration"
    assert attempt["diagnostics"] == ({"error_code": text, "error_type": text} if kept else {})


@pytest.mark.parametrize("value", ["", "muchos", "-1", "1e9", "NaN", "9" * 40, "٣", "2m59.56s y algo", "Wed, 21 Oct"])
def test_a_strange_header_is_left_out(api: TestClient, admin: psycopg.Connection, llm: LlmStub, value: str) -> None:
    strange = {name: value.encode().decode("latin-1") for name in [*GROQ_HEADERS, "retry-after"]}
    llm.answers(PICK, headers=strange, finish_reason=["stop"])

    assert ask(api).status_code == 200

    assert diagnostics(admin) == [{}]


@pytest.mark.parametrize(
    "body",
    [
        "<html>Too many requests</html>",
        {"error": "rate limit"},
        {"error": {"message": ["TPD"], "type": 7, "code": {"a": 1}}},
        {"detail": "slow down"},
    ],
)
def test_a_strange_error_body_still_rotates(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], body: Any
) -> None:
    providers["groq"].responds(429, body)
    providers["openrouter"].answers(PICK)

    assert ask(api).status_code == 200

    assert diagnostics(admin) == [{}, {"finish_reason": "stop"}]


def test_the_periods_of_groq_are_not_assumed_for_another_provider(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FALLBACK_CHAIN", "openrouter")
    providers["openrouter"].answers(PICK, headers=GROQ_HEADERS | {"retry-after": "2"})

    assert ask(api).status_code == 200

    assert diagnostics(admin) == [{"finish_reason": "stop", "retry_after_seconds": 2}]


# ---------- Sin proveedores ----------


def test_an_exhausted_chain_is_a_clear_error_that_changes_nothing(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FALLBACK_CHAIN", "groq,openrouter,huggingface")
    monkeypatch.setenv("HF_TOKEN", "")
    before = domain_data(admin)
    providers["groq"].responds(429, RATE_LIMIT)
    providers["openrouter"].responds(500, {"error": {"message": "boom"}})

    response = ask(api)

    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["reason"] == "llm_unavailable"
    assert detail["message"] == "El agente no pudo consultar al modelo de lenguaje. Probá de nuevo en un rato."
    [fallback, unavailable] = audit_after_skill(admin)
    assert fallback[0] == "LLM_FALLBACK"
    assert unavailable == (
        "LLM_UNAVAILABLE",
        {
            "reason": "chain_exhausted",
            "attempts": [
                {"provider": "groq", "cause": "rate_limit", "status": 429},
                {"provider": "openrouter", "cause": "server_error", "status": 500},
            ],
            "without_key": ["huggingface"],
        },
    )
    traces = admin.execute("SELECT DISTINCT trace_id::text, skill FROM audit_log WHERE stage LIKE 'LLM%'").fetchall()
    assert traces == [(detail["trace_id"], "recommend_albums")]
    assert domain_data(admin) == before


def errors(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.levelno == logging.ERROR]


NO_CREDIT = {"error": {"message": "Insufficient credits: org_secreta", "code": 402}}


def test_a_provider_without_credit_is_replaced_and_leaves_an_error_in_the_server_log(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], caplog: pytest.LogCaptureFixture
) -> None:
    providers["groq"].responds(402, NO_CREDIT)
    providers["openrouter"].answers(PICK)

    assert ask(api).status_code == 200

    assert [len(stub.requests) for stub in providers.values()] == [1, 1, 0, 0]
    assert audit_after_skill(admin) == [
        (
            "LLM_FALLBACK",
            {"failed_provider": "groq", "next_provider": "openrouter", "cause": "no_credit", "status": 402},
        ),
        DELIVERED,
    ]
    assert errors(caplog) == ["groq se quedó sin saldo: contestó HTTP 402"]


def test_without_credit_in_the_last_provider_the_chain_is_exhausted(
    api: TestClient,
    admin: psycopg.Connection,
    llm: LlmStub,
    caplog: pytest.LogCaptureFixture,
) -> None:
    llm.responds(402, NO_CREDIT)

    response = ask(api)

    assert (response.status_code, response.json()["detail"]["reason"]) == (503, "llm_unavailable")
    assert audit_after_skill(admin) == [
        (
            "LLM_UNAVAILABLE",
            {
                "reason": "chain_exhausted",
                "attempts": [{"provider": "groq", "cause": "no_credit", "status": 402}],
                "without_key": [],
            },
        )
    ]
    assert errors(caplog) == ["groq se quedó sin saldo: contestó HTTP 402"]


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (400, None), (401, None), (403, None), (404, None), (422, None),
        pytest.param(400, "model_decommissioned", id="400 with another code"),
        # Solo cuenta en un 400.
        pytest.param(401, "json_validate_failed", id="401 with the code of a generation failure"),
        pytest.param(400, ["json_validate_failed"], id="400 with a code that is not text"),
    ],
)
def test_a_configuration_error_is_recorded_and_does_not_rotate(
    api: TestClient,
    admin: psycopg.Connection,
    providers: dict[str, LlmStub],
    caplog: pytest.LogCaptureFixture,
    status: int,
    code: Any,
) -> None:
    before = domain_data(admin)
    error = {"message": "Invalid API Key: stub-key", "type": "invalid_request", "code": code}
    providers["groq"].responds(status, {"error": error})
    providers["openrouter"].answers(PICK)

    response = ask(api)

    assert response.status_code == 503
    assert response.json()["detail"]["reason"] == "llm_unavailable"
    assert [len(stub.requests) for stub in providers.values()] == [1, 0, 0, 0]
    assert audit_after_skill(admin) == [
        (
            "LLM_UNAVAILABLE",
            {
                "reason": "configuration_error",
                "attempts": [{"provider": "groq", "cause": "configuration", "status": status}],
                "without_key": [],
            },
        )
    ]
    assert errors(caplog) == [f"Revisá la configuración de groq: contestó HTTP {status}"]
    assert domain_data(admin) == before


SECRETS = [
    "stub-key",
    "openrouter-key",
    "huggingface-key",
    "org_secreta",
    "gsk_secreta",
    "Frase del proveedor",
    "lo que escribió",
]


def echoing(**fields: Any) -> dict[str, Any]:
    """Un error que repite todo lo que no puede salir."""
    message = f"{' '.join(SECRETS)} on tokens per day (TPD): Limit 5"
    return {"error": {"message": message, "failed_generation": "lo que escribió", **fields}}


# Entre las tres vueltas están todas las formas de fallar en las que un proveedor llega a contestar.
@pytest.mark.parametrize(
    ("failures", "status"),
    [
        pytest.param(
            [
                (429, echoing(type="org_secreta", code="gsk_secreta")),
                (400, echoing(type="openrouter-key", code="json_validate_failed")),
                (401, echoing(type="org_secreta", code="Frase del proveedor")),
            ],
            503,
            id="ends in a configuration error",
        ),
        pytest.param(
            [(413, echoing()), (402, echoing(code=402)), (500, echoing(code="gsk_secreta"))],
            200,
            id="without quota, credit or service",
        ),
        pytest.param(
            [
                (200, echoing(code=502)),
                (200, {"choices": [{"finish_reason": "org_secreta", "message": {"content": "{"}, **echoing()}]}),
                (200, f"<html>{' '.join(SECRETS)}</html>"),
            ],
            200,
            id="a 200 that is not an answer",
        ),
    ],
)
def test_keys_and_provider_messages_never_leave_the_server(
    api: TestClient,
    admin: psycopg.Connection,
    providers: dict[str, LlmStub],
    caplog: pytest.LogCaptureFixture,
    failures: list[tuple[int, Any]],
    status: int,
) -> None:
    # Desde DEBUG y con los loggers de todas las librerías, salvo `httpcore`: a ese nivel, que la API no enciende,
    # escribe los headers de cada respuesta tal como llegan.
    caplog.set_level(logging.DEBUG)
    strange = dict.fromkeys([*GROQ_HEADERS, "retry-after"], "org_secreta")
    for name, (failed_with, body) in zip(["groq", "openrouter", "huggingface"], failures, strict=True):
        providers[name].responds(failed_with, body, headers=strange)
    providers["ollama"].answers(PICK)

    response = ask(api)

    assert response.status_code == status
    assert len(providers["huggingface"].requests) == 1
    audited = str(admin.execute("SELECT * FROM audit_log").fetchall())
    logged = "\n".join(record.getMessage() for record in caplog.records if not record.name.startswith("httpcore"))
    for place in [response.text, audited, logged]:
        assert not [secret for secret in SECRETS if secret in place]


# ---------- El límite de la vuelta ----------


def test_a_turn_that_runs_out_of_time_is_a_clear_error_and_nothing_arrives_later(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TURN_TIMEOUT_SECONDS", "1")
    before = domain_data(admin)
    llm.answers(PICK, after_seconds=2)

    started = time.monotonic()
    response = ask(api)

    assert time.monotonic() - started < 2
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["reason"] == "time_limit"
    assert detail["message"] == "El agente tardó demasiado y cortó la vuelta sin cambiar nada. Probá de nuevo."
    expected = [("HARD_STOP", {"limit": "TURN_TIMEOUT_SECONDS", "seconds": 1})]
    assert audit_after_skill(admin) == expected

    # La respuesta del modelo llega cuando la vuelta ya terminó.
    time.sleep(1.5)
    assert audit_after_skill(admin) == expected
    assert domain_data(admin) == before


def test_the_time_of_the_turn_is_shared_by_every_rotation(
    api: TestClient, admin: psycopg.Connection, providers: dict[str, LlmStub], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Tres rotaciones llevan al menos 6 s, así que la vuelta termina antes de llegar al cuarto proveedor. Sobran 3,5 s
    # para que la primera quede registrada, también con la máquina cargada.
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "2")
    monkeypatch.setenv("TURN_TIMEOUT_SECONDS", "5.5")
    for stub in providers.values():
        stub.answers(PICK, after_seconds=10)

    response = ask(api)

    assert response.json()["detail"]["reason"] == "time_limit"
    stages = [stage for stage, _ in audit_after_skill(admin)]
    assert stages[0] == "LLM_FALLBACK"
    assert stages[-1] == "HARD_STOP"
    assert not providers["ollama"].requests


def test_the_time_of_the_turn_is_shared_by_the_correction(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TURN_TIMEOUT_SECONDS", "6")
    # Ninguna pasa sola el límite; las dos juntas sí. A la primera le sobran 4 s, para que lo que se audita después
    # entre también con la máquina cargada.
    llm.answers(INVENTED, after_seconds=2)
    llm.answers(PICK, after_seconds=4.5)

    assert ask(api).json()["detail"]["reason"] == "time_limit"
    assert [stage for stage, _ in audit_after_skill(admin)] == ["VALIDATION_FAILED", "HARD_STOP"]


def test_a_turn_that_already_has_its_outcome_is_not_cut(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TURN_TIMEOUT_SECONDS", "2")
    call_tool = turn.call_tool

    async def slow_to_record_the_outcome(name: str, arguments: dict[str, Any]) -> Any:
        if arguments["stage"] == "RECOMMENDATIONS_DELIVERED":
            await asyncio.sleep(2.5)
        return await call_tool(name, arguments)

    monkeypatch.setattr(turn, "call_tool", slow_to_record_the_outcome)
    llm.answers(PICK)

    assert ask(api).status_code == 200
    assert audit_after_skill(admin) == [DELIVERED]


# ---------- Los mocks de DEMO_MODE ----------

MOCK_PATHS = ["/mock-llm/v1/chat/completions", "/mock-slow/v1/chat/completions"]


@pytest.mark.parametrize("mode", [None, "", "0"])
@pytest.mark.parametrize("path", MOCK_PATHS)
def test_without_demo_mode_the_mocks_do_not_exist(
    api: TestClient, monkeypatch: pytest.MonkeyPatch, path: str, mode: str | None
) -> None:
    if mode is None:
        monkeypatch.delenv("DEMO_MODE", raising=False)
    else:
        monkeypatch.setenv("DEMO_MODE", mode)

    assert api.post(path, json={}).status_code == 404


def test_the_rate_limit_mock_answers_like_a_provider_without_quota(
    api: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEMO_MODE", "1")

    response = api.post(MOCK_PATHS[0], json={})

    assert response.status_code == 429
    assert response.headers["retry-after"] == "30"
    assert response.json() == {"error": {"message": "simulated rate limit", "type": "rate_limit_exceeded"}}


@contextmanager
def demo_server(**environment: str) -> Iterator[httpx.Client]:
    """La API real con uvicorn en un puerto libre y en un hilo propio, para evitar el arranque de otro intérprete."""
    with socket.create_server(("127.0.0.1", 0)) as sock:
        port = sock.getsockname()[1]
        base_url = f"http://127.0.0.1:{port}"
        overrides = {
            "DEMO_MODE": "1",
            "MOCK429_BASE_URL": f"{base_url}/mock-llm/v1",
            "MOCKSLOW_BASE_URL": f"{base_url}/mock-slow/v1",
            **environment,
        }
        previous = {key: os.environ.get(key) for key in overrides}
        os.environ.update(overrides)
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 15
            while not server.started:
                assert thread.is_alive(), "El servidor demo terminó antes de responder"
                assert time.monotonic() < deadline, "El servidor demo no respondió en 15 s"
                time.sleep(0.01)
            with httpx.Client(base_url=base_url, timeout=30) as client:
                yield client
        finally:
            server.should_exit = True
            thread.join(timeout=10)
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value


def test_demo_an_exhausted_provider_is_replaced(admin: psycopg.Connection, llm: LlmStub) -> None:
    llm.answers(PICK)

    with demo_server(FALLBACK_CHAIN="mock429,groq") as api:
        response = ask(api)

    assert response.status_code == 200
    assert audit_after_skill(admin) == [
        (
            "LLM_FALLBACK",
            {"failed_provider": "mock429", "next_provider": "groq", "cause": "rate_limit", "status": 429},
        ),
        DELIVERED,
    ]


def test_demo_the_chain_is_exhausted(admin: psycopg.Connection) -> None:
    with demo_server(FALLBACK_CHAIN="mock429") as api:
        response = ask(api)

    assert (response.status_code, response.json()["detail"]["reason"]) == (503, "llm_unavailable")
    [(stage, detail)] = audit_after_skill(admin)
    assert (stage, detail["reason"]) == ("LLM_UNAVAILABLE", "chain_exhausted")


def test_demo_the_turn_runs_out_of_time_without_blocking_the_api(admin: psycopg.Connection) -> None:
    with demo_server(FALLBACK_CHAIN="mockslow", TURN_TIMEOUT_SECONDS="2") as api, ThreadPoolExecutor() as threads:
        turn_running = threads.submit(ask, api)
        time.sleep(1)
        started = time.monotonic()
        assert api.get("/api/listeners").status_code == 200
        assert time.monotonic() - started < 0.5
        assert not turn_running.done()
        response = turn_running.result()

    assert (response.status_code, response.json()["detail"]["reason"]) == (503, "time_limit")
    assert audit_after_skill(admin) == [("HARD_STOP", {"limit": "TURN_TIMEOUT_SECONDS", "seconds": 2})]


def test_demo_a_slow_provider_is_replaced_if_the_turn_still_has_time(admin: psycopg.Connection, llm: LlmStub) -> None:
    llm.answers(PICK)

    with demo_server(FALLBACK_CHAIN="mockslow,groq", LLM_TIMEOUT_SECONDS="1") as api:
        response = ask(api)

    assert response.status_code == 200
    [(_, detail), delivered] = audit_after_skill(admin)
    assert (detail["failed_provider"], detail["cause"], delivered) == ("mockslow", "timeout", DELIVERED)

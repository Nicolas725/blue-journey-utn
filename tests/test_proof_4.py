"""La rotación de `groq` a `openrouter` de la Prueba 4 (docs/contratos/webapp-y-pruebas.md §13), sin Docker."""

import json
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import pytest

from proof_4_traceability_fallback import check_exhausted_chain, check_fallback_to_openrouter, traceability_and_fallback
from proof_kit import Output, Proof, StackError
from proof_kit.proof import CheckFailed
from proof_kit.report import Report

KEYS = {"GROQ_API_KEY": "clave-de-groq", "OPENROUTER_API_KEY": "clave-de-openrouter"}
RECEIVED = {"stage": "INTENT_RECEIVED", "detail": {}}
FALLBACK = {
    "stage": "LLM_FALLBACK",
    "detail": {"failed_provider": "groq", "next_provider": "openrouter", "cause": "rate_limit", "status": 429}
    | {"diagnostics": {"duration_ms": 12, "error_type": "rate_limit_exceeded", "retry_after_seconds": 30}},
}
ANSWERED = {
    "stage": "LLM_ANSWERED",
    "detail": {
        "provider": "openrouter",
        "model": "nvidia/nemotron-3.5-super-vl:free",
        "input_tokens": 3114,
        "output_tokens": 220,
        "diagnostics": {"duration_ms": 2140, "finish_reason": "stop"},
    },
}
DELIVERED = {"stage": "RECOMMENDATIONS_DELIVERED", "detail": {"album_ids": ["a-love-supreme-1965"]}}


class StackStandIn:
    """`Stack` sin Docker: anota lo que se recrea y devuelve siempre la misma auditoría."""

    def __init__(self, api: HTTPServer) -> None:
        self.api = api
        self.variables = dict(KEYS)
        self.trail: list[dict[str, Any]] = []
        self.recreated: list[dict[str, str]] = []

    def environment(self) -> dict[str, str]:
        return self.variables

    def recreate(self, service: str, *, health_status: int = 200, **overrides: str) -> None:
        self.recreated.append(overrides)

    def query(self, sql: str, **parameters: str) -> list[dict[str, Any]]:
        return self.trail

    def url(self, service: str) -> str:
        return f"http://127.0.0.1:{self.api.server_port}"


class RecommendationsApi(HTTPServer):
    status = 200
    answer: dict[str, Any] = {"response_type": "recommendations", "trace_id": "6f1c"}


class RecommendationsHandler(BaseHTTPRequestHandler):
    server: RecommendationsApi

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        payload = json.dumps(self.server.answer).encode()
        self.send_response(self.server.status)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *_: Any) -> None: ...


@pytest.fixture
def stack() -> Iterator[StackStandIn]:
    with RecommendationsApi(("127.0.0.1", 0), RecommendationsHandler) as api:
        Thread(target=api.serve_forever, args=(0.01,), daemon=True).start()
        yield StackStandIn(api)
        api.shutdown()


@pytest.fixture
def proof(stack: StackStandIn, tmp_path: Path) -> Proof:
    return Proof(Report("PRUEBA 4", script="proof_4.py"), Output(), stack, tmp_path / "PRUEBA.md")


@pytest.mark.parametrize("missing", KEYS)
def test_without_one_of_the_two_keys_it_says_which_one_before_touching_anything(
    proof: Proof, stack: StackStandIn, missing: str
) -> None:
    # Vacía, como la deja `.env.example`.
    stack.variables[missing] = ""

    with pytest.raises(StackError, match=f"Falta `{missing}` en `.env`"):
        traceability_and_fallback(proof)

    assert stack.recreated == []


def test_the_real_openrouter_answers_after_a_simulated_429_from_groq(proof: Proof, stack: StackStandIn) -> None:
    stack.trail = [RECEIVED, FALLBACK, ANSWERED, DELIVERED]

    check_fallback_to_openrouter(proof)

    [overrides] = stack.recreated
    # Solo `groq` va al mock: así su `429` no gasta cuota y OpenRouter es el real.
    assert overrides == {
        "DEMO_MODE": "1",
        "FALLBACK_CHAIN": "groq,openrouter",
        "GROQ_BASE_URL": "http://127.0.0.1:8000/mock-llm/v1",
    }
    report = proof.report.render()
    assert "simulado" in report
    assert "nvidia/nemotron-3.5-super-vl:free" in report


def but(row: dict[str, Any], **change: Any) -> dict[str, Any]:
    return row | {"detail": row["detail"] | change}


@pytest.mark.parametrize(
    "trail",
    [
        pytest.param([RECEIVED, FALLBACK, DELIVERED], id="nobody answered"),
        pytest.param([RECEIVED, FALLBACK, but(ANSWERED, provider="huggingface"), DELIVERED], id="another answered"),
        pytest.param([RECEIVED, FALLBACK, but(ANSWERED, input_tokens=None), DELIVERED], id="without tokens"),
        pytest.param([RECEIVED, ANSWERED, DELIVERED], id="no rotation"),
        pytest.param([RECEIVED, but(FALLBACK, failed_provider="mock429"), ANSWERED, DELIVERED], id="another failed"),
        pytest.param([RECEIVED, FALLBACK, ANSWERED], id="nothing delivered"),
    ],
)
def test_it_fails_if_the_audit_does_not_show_that_openrouter_answered(
    proof: Proof, stack: StackStandIn, trail: list[dict[str, Any]]
) -> None:
    stack.trail = trail

    with pytest.raises(CheckFailed):
        check_fallback_to_openrouter(proof)


@pytest.mark.parametrize(("cause", "passes"), [("rate_limit", True), ("timeout", False)])
def test_the_exhausted_chain_is_compared_without_the_diagnostics(
    proof: Proof, stack: StackStandIn, cause: str, passes: bool
) -> None:
    stack.api.status = 503
    stack.api.answer = {"detail": {"reason": "llm_unavailable", "trace_id": "6f1c"}}
    attempt = {"provider": "mock429", "cause": cause, "status": 429, "diagnostics": {"duration_ms": 9}}
    detail = {"reason": "chain_exhausted", "attempts": [attempt], "without_key": []}
    stack.trail = [RECEIVED, {"stage": "LLM_UNAVAILABLE", "detail": detail}]

    if passes:
        check_exhausted_chain(proof)
    else:
        with pytest.raises(CheckFailed):
            check_exhausted_chain(proof)

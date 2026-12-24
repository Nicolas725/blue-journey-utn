"""Una clave en lo que contestan los servicios deja la prueba `FALLIDA`, aunque en el reporte salga oculta (§13)."""

import json
import signal
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from typing import Any

import pytest

from proof_kit import Proof, run_proof
from proof_kit.output import HIDDEN
from proof_kit.stack import INTERRUPTIONS

# Las claves de mentira se arman por partes: así ningún buscador de credenciales las confunde con una real.
GROQ_KEY = "gsk_" + "a1B2" * 12
CONFIGURED_KEY = "clave-propia-sin-prefijo"
# La de `.env`, tapada por otra que define la terminal.
FILE_KEY = "la-otra-clave-sin-prefijo"
KEYS = [
    pytest.param(GROQ_KEY, id="a key shape"),
    pytest.param("bearer " + "0a1b2c3d" * 4, id="a lowercase bearer"),
    pytest.param(CONFIGURED_KEY, id="a configured value"),
    pytest.param(FILE_KEY, id="a value from .env"),
]


class StackStandIn:
    """`Stack` sin Docker: una API que contesta siempre `answer` y una base cuyas consultas devuelven `rows`."""

    def __init__(self, api_url: str) -> None:
        self.altered: list[str] = []
        self.api_url = api_url
        self.rows: list[dict[str, Any]] = [{"id": "ariel"}]

    def environment(self) -> dict[str, str]:
        return {"GROQ_API_KEY": CONFIGURED_KEY}

    def start(self) -> None: ...

    def execute(self, sql: str, **parameters: str) -> None: ...

    def query(self, sql: str, **parameters: str) -> list[dict[str, Any]]:
        return self.rows

    def url(self, service: str) -> str:
        return self.api_url


class Api(HTTPServer):
    answer: Any = {}


class ApiHandler(BaseHTTPRequestHandler):
    server: Api

    def do_GET(self) -> None:
        payload = json.dumps(self.server.answer).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *_: Any) -> None: ...


@pytest.fixture
def api_answer() -> Iterator[Api]:
    with Api(("127.0.0.1", 0), ApiHandler) as server:
        Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        yield server
        server.shutdown()


@pytest.fixture
def stack(api_answer: Api, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> StackStandIn:
    stand_in = StackStandIn(f"http://127.0.0.1:{api_answer.server_port}")
    monkeypatch.setattr("proof_kit.proof.Stack", lambda: stand_in)
    monkeypatch.setattr("proof_kit.anti_leak.ROOT", tmp_path)
    (tmp_path / ".env.example").write_text("GROQ_API_KEY=\n")
    (tmp_path / ".env").write_text(f"GROQ_API_KEY={FILE_KEY}\n")
    return stand_in


@pytest.fixture
def run(
    stack: StackStandIn, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> Iterator:
    """Corre una prueba entera. Devuelve el código de salida, el reporte y lo que salió por la consola."""
    monkeypatch.setattr("proof_kit.proof.EVIDENCE_DIR", tmp_path)
    handlers = {number: signal.getsignal(number) for number in INTERRUPTIONS}

    def run(steps: Callable[[Proof], None]) -> tuple[int, str, str]:
        with pytest.raises(SystemExit) as finished:
            run_proof(steps, title="PRUEBA", evidence="PRUEBA.md")
        return finished.value.code, (tmp_path / "PRUEBA.md").read_text(encoding="utf-8"), capsys.readouterr().out

    yield run
    for number, handler in handlers.items():
        signal.signal(number, handler)


def test_a_run_without_keys_passes(run, api_answer: Api) -> None:
    api_answer.answer = {"message": "Las claves de Groq empiezan con gsk_ y viajan como Bearer token."}

    code, report, _ = run(lambda proof: proof.check_equal("Responde", proof.request("GET", "/").status_code, 200))

    assert code == 0
    assert "**APROBADA**" in report


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("max_lines", [80, 1], ids=["shown", "cut from the report"])
def test_a_key_in_a_response_fails_the_proof(run, api_answer: Api, key: str, max_lines: int) -> None:
    api_answer.answer = {"status": "ok", "message": f"Falló con {key}"}

    code, report, console = run(
        lambda proof: proof.check_equal("Responde", proof.request("GET", "/", max_lines=max_lines).status_code, 200)
    )

    assert code == 1
    assert "**FALLIDA**" in report
    assert "respuesta de `GET /`:3 (" in report
    assert "respuesta de `GET /`:3 (" in console
    assert key not in report + console
    assert (HIDDEN in report) == (max_lines == 80)


@pytest.mark.parametrize("key", KEYS)
def test_a_key_in_a_database_row_fails_the_proof(run, stack: StackStandIn, key: str) -> None:
    def steps(proof: Proof) -> None:
        stack.rows = [{"stage": "INTENT_RECEIVED", "detail": {"human_intent": f"agregá {key}"}}]
        proof.audit_trail("6f1c0a52-3c1e-4d0f-9a51-0d6f5f0e7a11")
        proof.check("algo que se verifica", True)

    code, report, console = run(steps)

    assert code == 1
    # La línea del reporte donde quedó oculta.
    [line] = [number for number, text in enumerate(report.splitlines(), start=1) if "agregá" in text]
    assert f"PRUEBA.md:{line} (" in report
    assert key not in report + console


def test_a_key_is_reported_even_if_another_check_already_failed(run, api_answer: Api) -> None:
    api_answer.answer = {"message": GROQ_KEY}

    _, report, _ = run(lambda proof: proof.check_equal("Responde", proof.request("GET", "/").status_code, 201))

    assert "Responde. Se esperaba `201`" in report
    assert "respuesta de `GET /`:2 (una clave de Groq)" in report

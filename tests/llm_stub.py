"""Un proveedor LLM compatible con OpenAI, falso pero alcanzado por HTTP real: lo único que la suite reemplaza."""

import json
import time
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any


class LlmStub(ThreadingHTTPServer):
    """Contesta lo que se le cargó con `answers`, en orden, y guarda cada pedido que recibe."""

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), LlmStubHandler)
        self.base_url = f"http://127.0.0.1:{self.server_port}/v1"
        self.requests: list[dict[str, Any]] = []
        self.authorizations: list[str | None] = []
        self._responses: list[tuple[int, dict[str, Any] | str, float]] = []

    def answers(self, output: Any, *, tokens: tuple[int, int] | None = (1, 1), after_seconds: float = 0) -> None:
        """La próxima respuesta del modelo. Un `str` viaja tal cual; cualquier otra cosa, como JSON.

        `tokens` son los de entrada y los de salida, o `None` si el proveedor no los informa.
        """
        content = output if isinstance(output, str) else json.dumps(output, ensure_ascii=False)
        usage = tokens and {"prompt_tokens": tokens[0], "completion_tokens": tokens[1], "total_tokens": sum(tokens)}
        self.responds(
            200,
            {
                "id": "chatcmpl-stub",
                "object": "chat.completion",
                "created": 1766300000,
                "model": "stub",
                "choices": [
                    {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}
                ],
                "usage": usage,
            },
            after_seconds=after_seconds,
        )

    def responds(self, status: int, body: dict[str, Any] | str, *, after_seconds: float = 0) -> None:
        """La próxima respuesta HTTP completa, para simular fallas del proveedor. Un `str` viaja como HTML."""
        self._responses.append((status, body, after_seconds))

    def next_response(self) -> tuple[int, dict[str, Any] | str, float]:
        if self._responses:
            return self._responses.pop(0)
        return 500, {"error": {"message": "El stub no tiene más respuestas cargadas", "type": "stub_is_empty"}}, 0


class LlmStubHandler(BaseHTTPRequestHandler):
    server: LlmStub

    def do_POST(self) -> None:
        self.server.authorizations.append(self.headers.get("Authorization"))
        self.server.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        status, body, seconds = (
            self.server.next_response()
            if self.path == "/v1/chat/completions"
            else (404, {"error": {"message": f"Ruta desconocida: {self.path}", "type": "not_found"}}, 0)
        )
        time.sleep(seconds)
        payload = (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html" if isinstance(body, str) else "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        try:
            self.wfile.write(payload)
        except ConnectionError:
            pass  # La API ya cortó: es lo que tiene que hacer cuando se le vence el tiempo.

    def log_message(self, *_: Any) -> None:
        pass


@contextmanager
def running_llm_stub() -> Iterator[LlmStub]:
    with LlmStub() as stub:
        Thread(target=stub.serve_forever, args=(0.01,), daemon=True).start()
        yield stub
        stub.shutdown()

"""Un proveedor LLM compatible con OpenAI, falso pero alcanzado por HTTP real: lo único que la suite reemplaza."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


class LlmStub(ThreadingHTTPServer):
    """Contesta lo que se le cargó con `answers`, en orden, y guarda cada pedido que recibe."""

    def __init__(self) -> None:
        super().__init__(("127.0.0.1", 0), LlmStubHandler)
        self.base_url = f"http://127.0.0.1:{self.server_port}/v1"
        self.requests: list[dict[str, Any]] = []
        self.authorizations: list[str | None] = []
        self._responses: list[tuple[int, dict[str, Any]]] = []

    def answers(self, output: Any) -> None:
        """La próxima respuesta del modelo. Un `str` viaja tal cual; cualquier otra cosa, como JSON."""
        content = output if isinstance(output, str) else json.dumps(output, ensure_ascii=False)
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
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    def responds(self, status: int, body: dict[str, Any]) -> None:
        """La próxima respuesta HTTP completa, para simular fallas del proveedor."""
        self._responses.append((status, body))

    def next_response(self) -> tuple[int, dict[str, Any]]:
        if self._responses:
            return self._responses.pop(0)
        return 500, {"error": {"message": "El stub no tiene más respuestas cargadas", "type": "stub_is_empty"}}


class LlmStubHandler(BaseHTTPRequestHandler):
    server: LlmStub

    def do_POST(self) -> None:
        self.server.authorizations.append(self.headers.get("Authorization"))
        self.server.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        status, body = (
            self.server.next_response()
            if self.path == "/v1/chat/completions"
            else (404, {"error": {"message": f"Ruta desconocida: {self.path}", "type": "not_found"}})
        )
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *_: Any) -> None:
        pass

"""Un MCP que falla en el momento justo, para probar qué pasa a mitad de una vuelta."""

import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import httpx

SLOW_SECONDS = 1.5


class FailingMcp(ThreadingHTTPServer):
    """El MCP real detrás de un intermediario que lo hace fallar después de `calls_left` llamadas a Tools o lecturas de Resources.

    `failure` dice cómo: `drops` corta sin pasar el pedido, `hangs` no contesta, `switches off` responde como con
    `MCP_ENABLED=false`, `loses the answer` pasa el pedido pero corta antes de contestar, `loses one answer` hace
    lo mismo una sola vez y después anda bien, y `slows down` contesta bien, pero `SLOW_SECONDS` después.
    """

    calls_left = 0
    failure = "drops"
    failed = False

    def __init__(self, upstream: str, disabled: str) -> None:
        super().__init__(("127.0.0.1", 0), FailingMcpHandler)
        self.upstream = upstream
        self.disabled = disabled


class FailingMcpHandler(BaseHTTPRequestHandler):
    server: FailingMcp

    def do_GET(self) -> None:
        self.forward()

    def do_POST(self) -> None:
        self.forward()

    def forward(self) -> None:
        server = self.server
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if b'"tools/call"' in body or b'"resources/read"' in body:
            server.failed = server.failed or server.calls_left == 0
            server.calls_left -= 1
        if server.failed and server.failure == "drops":
            self.close_connection = True
            return
        if server.failed and server.failure == "hangs":
            time.sleep(3)
            self.close_connection = True
            return
        if server.failed and server.failure == "slows down":
            time.sleep(SLOW_SECONDS)
        upstream = server.disabled if server.failed and server.failure == "switches off" else server.upstream
        headers = {name: value for name, value in self.headers.items() if name.lower() != "host"}
        answer = httpx.request(self.command, f"{upstream}{self.path}", content=body, headers=headers)
        if server.failed and server.failure in ["loses the answer", "loses one answer"]:
            server.failed = server.failure == "loses the answer"
            self.close_connection = True
            return
        self.send_response(answer.status_code)
        self.send_header("Content-Type", answer.headers.get("Content-Type", "application/json"))
        self.send_header("Content-Length", str(len(answer.content)))
        self.end_headers()
        self.wfile.write(answer.content)

    def log_message(self, *_: Any) -> None:
        pass

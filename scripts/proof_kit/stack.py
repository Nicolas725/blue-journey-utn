"""Los servicios de Docker Compose, manejados desde afuera: configuración temporal, salud y consultas a la base."""

import json
import os
import signal
import subprocess
import sys
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Literal

import httpx

ROOT = Path(__file__).parents[2]

Service = Literal["api", "mcp"]

CONTAINER_PORTS: dict[Service, int] = {"api": 8000, "mcp": 8001}
HEALTH_TIMEOUT_SECONDS = 15

# Ctrl+C y los cierres pedidos desde afuera. `SIGBREAK` existe solo en Windows.
INTERRUPTIONS = [getattr(signal, name) for name in ("SIGINT", "SIGTERM", "SIGBREAK") if hasattr(signal, name)]

# En su propio grupo, Ctrl+C le llega al script pero no a `docker compose`.
if sys.platform == "win32":
    CREATION_FLAGS = subprocess.CREATE_NEW_PROCESS_GROUP
    PROCESS_GROUP: int | None = None
else:
    CREATION_FLAGS = 0
    PROCESS_GROUP = 0


class StackError(Exception):
    """Docker Compose, la base o un servicio no hicieron lo que se les pidió."""


@contextmanager
def interruptions_on_hold() -> Iterator[None]:
    """Una interrupción espera a que termine el bloque.

    `subprocess.run` mata al proceso si lo interrumpen, y un contenedor recreado a medias no se puede restaurar.
    """
    received: list[int] = []
    # Las que ya se ignoran siguen así: es lo que hace `run_proof` mientras restaura.
    held = [number for number in INTERRUPTIONS if signal.getsignal(number) is not signal.SIG_IGN]
    previous = {number: signal.signal(number, lambda number, _: received.append(number)) for number in held}
    try:
        yield
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)
    if received:
        raise KeyboardInterrupt


class Stack:
    """El entorno del usuario, elegido como lo elige Docker Compose: variables de la terminal y después `.env`."""

    def __init__(self) -> None:
        self._urls: dict[Service, str] = {}
        # Los servicios detenidos o con configuración temporal, que hay que restaurar.
        self.altered: list[Service] = []

    def compose(self, *arguments: str, stdin: str | None = None, **overrides: str) -> str:
        """Los `overrides` viajan solo en el entorno de este proceso, donde le ganan a `.env`."""
        try:
            with interruptions_on_hold():
                result = subprocess.run(
                    ["docker", "compose", *arguments],
                    cwd=ROOT,
                    env={**os.environ, **overrides},
                    input=stdin,
                    stdin=subprocess.DEVNULL if stdin is None else None,
                    capture_output=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=CREATION_FLAGS,
                    process_group=PROCESS_GROUP,
                )
        except FileNotFoundError:
            raise StackError("No se encontró `docker`. Instalá Docker Desktop y volvé a probar.") from None
        if result.returncode != 0:
            raise StackError(f"Falló `docker compose {' '.join(arguments)}`: {result.stderr.strip()[-1500:]}")
        return result.stdout

    def environment(self) -> dict[str, str]:
        """Las variables que ve Docker Compose, ya combinadas con `.env`. Incluye las claves: nunca se muestra."""
        lines = self.compose("config", "--environment").splitlines()
        return dict(line.split("=", 1) for line in lines if "=" in line)

    def start(self) -> None:
        """Deja `api` y `mcp` con la configuración del usuario, también si una corrida anterior murió sin restaurar."""
        running = self.compose("ps", "--services", "--status", "running").split()
        if not {"db", "api"} <= set(running):
            raise StackError(
                "Los servicios no están levantados. Corré `docker compose up -d --wait` y "
                "`docker compose exec api uv run python -m app.seed`, y volvé a probar."
            )
        # No recrea lo que ya está corriendo con esa configuración.
        self.compose("up", "-d", "--no-deps", "mcp", "api")
        for service, port in CONTAINER_PORTS.items():
            # El puerto sale del contenedor: la prueba habla siempre con los mismos servicios que apaga.
            self._urls[service] = f"http://{self.compose('port', service, str(port)).strip()}"
            self.wait_for_health(service)

    def url(self, service: Service) -> str:
        return self._urls[service]

    # ---------- Configuración temporal ----------

    def stop(self, service: Service) -> None:
        self._mark(service)
        self.compose("stop", service)

    def recreate(self, service: Service, *, health_status: int = 200, **overrides: str) -> None:
        self._mark(service)
        self._recreate(service, health_status, **overrides)

    def restore(self) -> None:
        """Vuelve a la configuración del usuario. Hasta que no contesta, el servicio sigue pendiente de restaurar."""
        while self.altered:
            self._recreate(self.altered[0], 200)
            self.altered.pop(0)

    def _mark(self, service: Service) -> None:
        # Antes de tocarlo: así también se restaura si el comando se corta por la mitad.
        if service not in self.altered:
            self.altered.append(service)

    def _recreate(self, service: Service, health_status: int, **overrides: str) -> None:
        self.compose("up", "-d", "--force-recreate", "--no-deps", service, **overrides)
        self.wait_for_health(service, health_status)

    def wait_for_health(self, service: Service, status: int = 200) -> None:
        deadline = time.monotonic() + HEALTH_TIMEOUT_SECONDS
        last_answer = "no contesta"
        while time.monotonic() < deadline:
            try:
                answer = httpx.get(f"{self.url(service)}/health", timeout=2, trust_env=False)
                if answer.status_code == status:
                    return
                last_answer = f"responde {answer.status_code}"
            except httpx.TransportError:
                last_answer = "no contesta"
            time.sleep(0.3)
        raise StackError(
            f"`{service}` {last_answer} en `/health` después de {HEALTH_TIMEOUT_SECONDS} s (se esperaba {status})."
        )

    # ---------- PostgreSQL, sin driver ----------

    def query(self, sql: str, **parameters: str) -> list[dict[str, Any]]:
        """Las filas de un `SELECT`. Los parámetros se escriben `:'nombre'`, la sintaxis de `psql`."""
        rows = self._psql(f"SELECT coalesce(json_agg(q), '[]') FROM (\n{sql}\n) AS q;", parameters)
        return json.loads(rows)

    def execute(self, sql: str, **parameters: str) -> None:
        """Una o más sentencias, en una sola transacción."""
        self._psql(sql, parameters)

    def _psql(self, sql: str, parameters: Mapping[str, str]) -> str:
        variables = [argument for name, value in parameters.items() for argument in ("-v", f"{name}={value}")]
        command = ["psql", "-X", "-q", "-A", "-t", "--single-transaction", "-v", "ON_ERROR_STOP=1", *variables]
        # Por la entrada estándar: con `-c`, `psql` no reemplaza las variables.
        return self.compose("exec", "-T", "db", *command, "-U", "bj_admin", "-d", "blue_journey", stdin=sql)

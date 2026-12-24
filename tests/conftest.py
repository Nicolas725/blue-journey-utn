"""Entorno de la suite: PostgreSQL real con los 3 roles, en una base propia que se crea de cero en cada corrida."""

import os
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.api.main import app
from app.seed import seed
from failing_mcp import FailingMcp
from llm_stub import LlmStub, running_llm_stub


def _configure_worker_database() -> str:
    """Si corre bajo `pytest-xdist`, aísla una base `_test` propia para este worker."""
    admin_url = os.environ["DATABASE_URL_ADMIN"]
    base_name = conninfo_to_dict(admin_url)["dbname"]
    assert base_name.endswith("_test"), f"La suite borra su base: {base_name!r} no es una base de pruebas"
    worker_id = os.environ.get("PYTEST_XDIST_WORKER", "master")
    if worker_id == "master":
        return admin_url
    worker_name = f"{base_name.removesuffix('_test')}_{worker_id}_test"
    for variable in ("DATABASE_URL_ADMIN", "DATABASE_URL_MCP", "DATABASE_URL_API"):
        os.environ[variable] = make_conninfo(os.environ[variable], dbname=worker_name)
    return os.environ["DATABASE_URL_ADMIN"]


ADMIN_URL = _configure_worker_database()
INIT_DIR = Path(__file__).parent.parent / "db" / "init"
# Cada worker abre hasta ~17 conexiones (mcp + disabled_mcp + api + langgraph + admin);
# con el `max_connections=100` por defecto de PostgreSQL, 4 workers dejan margen incluso si la stack está arriba.
MAX_AUTO_WORKERS = 4


def pytest_xdist_auto_num_workers(config: pytest.Config) -> int:
    return min(os.cpu_count() or 1, MAX_AUTO_WORKERS)
# En orden que respeta las claves foráneas; sin permisos para `bj_api` ni `bj_mcp`.
SEEDED_TABLES = (
    "albums",
    "musicians",
    "styles",
    "album_musicians",
    "album_styles",
    "album_relations",
    "listeners",
    "personal_library",
)

# Para que un `assert` que falla en esos módulos muestre los valores, como en un test.
pytest.register_assert_rewrite("library_change", "database_rows")


@pytest.fixture(scope="session", autouse=True)
def test_database() -> None:
    """Crea la base de pruebas con los mismos .sql que usa el contenedor `db` y guarda el estado del seed."""
    name = conninfo_to_dict(ADMIN_URL)["dbname"]
    assert name.endswith("_test"), f"La suite borra su base: {name!r} no es una base de pruebas"

    with psycopg.connect(make_conninfo(ADMIN_URL, dbname="postgres"), autocommit=True) as server:
        server.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        server.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    with psycopg.connect(ADMIN_URL) as database:
        for script in sorted(INIT_DIR.glob("*.sql")):
            database.execute(script.read_text(encoding="utf-8"))
    seed(ADMIN_URL)
    with psycopg.connect(ADMIN_URL) as database:
        database.execute("CREATE SCHEMA seed_snapshot")
        for table in SEEDED_TABLES:
            database.execute(
                sql.SQL("CREATE TABLE seed_snapshot.{} AS TABLE public.{}").format(
                    sql.Identifier(table), sql.Identifier(table)
                )
            )


@pytest.fixture(autouse=True)
def seeded_database(test_database: None) -> None:
    """Cada test arranca con el estado exacto que deja el seed, restaurado desde `seed_snapshot`."""
    with psycopg.connect(ADMIN_URL) as database:
        tables = database.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'").fetchall()
        database.execute(
            sql.SQL("TRUNCATE {} RESTART IDENTITY CASCADE").format(
                sql.SQL(", ").join(sql.Identifier(name) for (name,) in tables)
            )
        )
        for table in SEEDED_TABLES:
            database.execute(
                sql.SQL("INSERT INTO public.{} SELECT * FROM seed_snapshot.{}").format(
                    sql.Identifier(table), sql.Identifier(table)
                )
            )
        # Los INSERT explícitos no avanzan el SERIAL de `album_relations`.
        database.execute(
            "SELECT setval("
            " pg_get_serial_sequence('public.album_relations', 'id'),"
            " COALESCE((SELECT MAX(id) FROM public.album_relations), 1),"
            " EXISTS (SELECT 1 FROM public.album_relations)"
            ")"
        )


@pytest.fixture(autouse=True)
def llm(monkeypatch: pytest.MonkeyPatch) -> Iterator[LlmStub]:
    """El único proveedor LLM de todos los tests. Es `autouse` para que ninguno pueda llamar al real."""
    with running_llm_stub() as stub:
        monkeypatch.setenv("FALLBACK_CHAIN", "groq")
        monkeypatch.setenv("GROQ_BASE_URL", stub.base_url)
        monkeypatch.setenv("GROQ_API_KEY", "stub-key")
        yield stub


@pytest.fixture
def api() -> Iterator[TestClient]:
    """La API completa en su frontera HTTP, con su ciclo de vida (pool de conexiones incluido)."""
    with TestClient(app) as client:
        yield client


@pytest.fixture
def admin(test_database: None) -> Iterator[psycopg.Connection]:
    """Conexión de `bj_admin`, para preparar y mirar datos."""
    with psycopg.connect(ADMIN_URL, autocommit=True) as connection:
        yield connection


def free_port() -> int:
    """Reserva un puerto efímero libre en loopback."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


@pytest.fixture(scope="session")
def mcp_url(test_database: None) -> Iterator[str]:
    """Levanta el servidor MCP real, en su propio proceso y conectado a la base de pruebas."""
    previous = os.environ.get("MCP_URL")
    with mcp_process(port=free_port(), enabled="true") as url:
        os.environ["MCP_URL"] = url
        try:
            yield url
        finally:
            if previous is None:
                os.environ.pop("MCP_URL", None)
            else:
                os.environ["MCP_URL"] = previous


@pytest.fixture(scope="session")
def disabled_mcp_url(test_database: None) -> Iterator[str]:
    """Otro servidor MCP real, vivo pero apagado con `MCP_ENABLED=false`."""
    with mcp_process(port=free_port(), enabled="false") as url:
        yield url


@pytest.fixture
def stopped_mcp_url() -> str:
    """Nadie escucha ahí, como cuando se detiene el contenedor `mcp`."""
    return f"http://127.0.0.1:{free_port()}"


@pytest.fixture
def hung_mcp_url() -> Iterator[str]:
    """Acepta la conexión y nunca contesta."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        yield f"http://127.0.0.1:{server.getsockname()[1]}"


@pytest.fixture
def failing_mcp(mcp_url: str, disabled_mcp_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[FailingMcp]:
    with FailingMcp(mcp_url, disabled_mcp_url) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        monkeypatch.setenv("MCP_URL", f"http://127.0.0.1:{server.server_port}")
        yield server
        server.shutdown()


@contextmanager
def mcp_process(port: int, enabled: str) -> Iterator[str]:
    url = f"http://127.0.0.1:{port}"
    environment = {**os.environ, "MCP_LISTEN_PORT": str(port), "MCP_ENABLED": enabled}
    process = subprocess.Popen([sys.executable, "-m", "app.mcp_server"], env=environment)
    try:
        wait_until_it_answers(url, process)
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


def wait_until_it_answers(url: str, process: subprocess.Popen, timeout_seconds: float = 15) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        assert process.poll() is None, "El servidor MCP terminó antes de responder"
        try:
            httpx.get(f"{url}/health", timeout=1)
            return
        except httpx.TransportError:
            pass
        time.sleep(0.1)
    raise TimeoutError(f"El servidor MCP no respondió en {timeout_seconds} s")

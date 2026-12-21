"""Entorno de la suite: PostgreSQL real con los 3 roles, en una base propia que se crea de cero en cada corrida."""

import os
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.api.main import app
from app.seed import seed

ADMIN_URL = os.environ["DATABASE_URL_ADMIN"]
INIT_DIR = Path(__file__).parent.parent / "db" / "init"


@pytest.fixture(scope="session", autouse=True)
def test_database() -> None:
    """Crea la base de pruebas con los mismos .sql que usa el contenedor `db`."""
    name = conninfo_to_dict(ADMIN_URL)["dbname"]
    assert name.endswith("_test"), f"La suite borra su base: {name!r} no es una base de pruebas"

    with psycopg.connect(make_conninfo(ADMIN_URL, dbname="postgres"), autocommit=True) as server:
        server.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
        server.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    with psycopg.connect(ADMIN_URL) as database:
        for script in sorted(INIT_DIR.glob("*.sql")):
            database.execute(script.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def seeded_database(test_database: None) -> None:
    """Cada test arranca con el estado exacto que deja el seed."""
    with psycopg.connect(ADMIN_URL) as database:
        tables = database.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'").fetchall()
        database.execute(
            sql.SQL("TRUNCATE {} RESTART IDENTITY CASCADE").format(
                sql.SQL(", ").join(sql.Identifier(name) for (name,) in tables)
            )
        )
    seed(ADMIN_URL)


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


@pytest.fixture(scope="session")
def mcp_url(test_database: None) -> Iterator[str]:
    """Levanta el servidor MCP real, en su propio proceso y conectado a la base de pruebas."""
    url = "http://127.0.0.1:8001"
    process = subprocess.Popen([sys.executable, "-m", "app.mcp_server"])
    try:
        wait_until_healthy(url, process)
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


def wait_until_healthy(url: str, process: subprocess.Popen, timeout_seconds: float = 15) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        assert process.poll() is None, "El servidor MCP terminó antes de responder"
        try:
            if httpx.get(f"{url}/health", timeout=1).is_success:
                return
        except httpx.TransportError:
            pass
        time.sleep(0.1)
    raise TimeoutError(f"El servidor MCP no respondió en {timeout_seconds} s")

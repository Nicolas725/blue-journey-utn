"""Prueba 1: quién puede escribir, según `/openapi.json` y PostgreSQL (docs/contratos/webapp-y-pruebas.md §13).

Cada control se ve pasar con la aplicación real y fallar con la violación plantada. Lo demás de la prueba corre en vivo.
"""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import httpx
import psycopg
import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient
from psycopg.rows import dict_row
from starlette.routing import Mount, WebSocketRoute

from app.api import cowork
from app.api.main import app
from proof_1_zero_blind_buttons import MIGRATED_WRITES, check_only_the_agent_accepts_writes, check_the_api_only_reads
from proof_kit import Proof
from proof_kit.output import Output
from proof_kit.proof import CheckFailed
from proof_kit.report import Report

API_URL = "http://api.test"


class StackStandIn:
    """`Stack` sin Docker: consulta la base de la suite con el rol `bj_admin`, igual que `psql` en las pruebas."""

    def __init__(self, admin: psycopg.Connection) -> None:
        self.admin = admin

    def url(self, service: str) -> str:
        return API_URL

    def query(self, sql: str, **parameters: str) -> list[dict[str, Any]]:
        return self.admin.cursor(row_factory=dict_row).execute(sql).fetchall()


@pytest.fixture
def proof(admin: psycopg.Connection, tmp_path: Path) -> Iterator[Proof]:
    # Lo que un test le haga a los permisos se deshace al terminar.
    with admin.transaction(force_rollback=True):
        yield Proof(Report("PRUEBA", script="proof.py"), Output(), StackStandIn(admin), tmp_path / "PRUEBA.md")


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Callable[[FastAPI], None]:
    """Los pedidos de la prueba los contesta esa aplicación."""

    def serve(application: FastAPI) -> None:
        client = TestClient(application, base_url=API_URL)

        def request(method: str, url: str, *, headers: Any, json: Any, **_: Any) -> httpx.Response:
            return client.request(method, url, headers=headers, json=json)

        monkeypatch.setattr("proof_kit.proof.httpx.request", request)

    return serve


# ---------- Rutas de la API ----------


def test_only_cowork_accepts_writes_in_the_real_api(proof: Proof, serve: Callable[[FastAPI], None]) -> None:
    serve(app)

    check_only_the_agent_accepts_writes(proof)

    assert "❌" not in proof.report.render()
    assert "`POST /cowork/approve`, `POST /cowork/intent`" in proof.report.render()


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", ["/api/library", "/coworker/library"])
def test_a_write_route_outside_cowork_fails_the_proof(
    proof: Proof, serve: Callable[[FastAPI], None], method: str, path: str
) -> None:
    planted = FastAPI()
    planted.include_router(cowork.router)
    planted.add_api_route(path, lambda: None, methods=[method])
    serve(planted)

    with pytest.raises(CheckFailed):
        check_only_the_agent_accepts_writes(proof)

    assert f"Aceptan cambios: `{method} {path}`" in proof.report.render()


def test_an_api_that_does_not_publish_its_routes_fails_the_proof(
    proof: Proof, serve: Callable[[FastAPI], None]
) -> None:
    serve(FastAPI(openapi_url=None))

    with pytest.raises(CheckFailed):
        check_only_the_agent_accepts_writes(proof)


def writes_outside_cowork(application: FastAPI) -> set[str]:
    """Las rutas reales, publicadas o no, que no son solo de lectura. Una sin métodos, como un `Mount`, cuenta."""
    return {
        f"{method} {route.path}"
        for route in iter_route_contexts(application.routes)
        for method in route.methods or {"?"}
        if method not in ("GET", "HEAD") and not (route.path or "").startswith("/cowork/")
    }


def test_only_the_demo_mocks_accept_writes_outside_cowork_even_among_the_hidden_routes() -> None:
    # Sin `DEMO_MODE=1` contestan 404 (tests/test_llm_fallback.py).
    assert writes_outside_cowork(app) == {
        "POST /mock-llm/v1/chat/completions",
        "POST /mock-slow/v1/chat/completions",
    }


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_a_hidden_write_route_is_only_seen_among_the_real_routes(
    proof: Proof, serve: Callable[[FastAPI], None], method: str
) -> None:
    hidden = APIRouter(prefix="/api", include_in_schema=False)
    hidden.add_api_route("/library", lambda: None, methods=[method])
    planted = FastAPI()
    planted.include_router(cowork.router)
    planted.include_router(hidden)
    serve(planted)

    check_only_the_agent_accepts_writes(proof)

    assert writes_outside_cowork(planted) == {f"{method} /api/library"}


@pytest.mark.parametrize("route", [Mount("/admin", app=FastAPI()), WebSocketRoute("/admin", lambda _: None)])
def test_a_route_without_methods_counts_as_a_write(route: Mount | WebSocketRoute) -> None:
    assert writes_outside_cowork(FastAPI(routes=[route])) == {"? /admin"}


# ---------- Permisos de `bj_api` ----------


def test_the_api_role_only_reads_the_domain_tables(proof: Proof) -> None:
    check_the_api_only_reads(proof)

    report = proof.report.render()
    assert "❌" not in report
    for table in ("albums", "listeners", "personal_library", "proposals", "audit_log"):
        assert f"| {table} | SELECT |" in report


@pytest.mark.parametrize(
    "grant",
    [
        "INSERT ON personal_library",
        "UPDATE ON proposals",
        "DELETE ON audit_log",
        "TRUNCATE ON albums",
        # Un permiso sobre una sola columna también deja escribir.
        "UPDATE (title) ON albums",
    ],
)
def test_a_write_permission_of_the_api_role_fails_the_proof(
    proof: Proof, admin: psycopg.Connection, grant: str
) -> None:
    admin.execute(f"GRANT {grant} TO bj_api")

    with pytest.raises(CheckFailed):
        check_the_api_only_reads(proof)

    verb, table = grant.split()[0], grant.split()[-1]
    assert f"Tiene otros permisos en: `{table}` (SELECT, {verb})" in proof.report.render()


def test_a_permission_given_to_every_role_fails_the_proof(proof: Proof, admin: psycopg.Connection) -> None:
    admin.execute("GRANT INSERT ON listeners TO PUBLIC")

    with pytest.raises(CheckFailed):
        check_the_api_only_reads(proof)


def test_a_new_table_the_api_role_can_write_fails_the_proof(proof: Proof, admin: psycopg.Connection) -> None:
    admin.execute("CREATE TABLE preferences (id int)")
    admin.execute("GRANT SELECT, INSERT ON preferences TO bj_api")

    with pytest.raises(CheckFailed):
        check_the_api_only_reads(proof)


def test_not_finding_any_table_of_the_api_role_fails_the_proof(proof: Proof, admin: psycopg.Connection) -> None:
    admin.execute("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM bj_api")

    with pytest.raises(CheckFailed):
        check_the_api_only_reads(proof)


# ---------- La tabla de escrituras ----------


def test_the_table_has_only_the_two_writes_that_were_built() -> None:
    rows = [line for line in MIGRATED_WRITES.splitlines() if line.startswith("|")][2:]

    assert [row.split(" | ")[0] for row in rows] == [
        "| Agregar a la Biblioteca personal",
        "| Quitar de la Biblioteca personal",
    ]


def test_the_report_says_which_writes_are_out_of_scope_and_how_the_seed_catalog_is_loaded() -> None:
    [out_of_scope] = [line for line in MIGRATED_WRITES.splitlines() if "fuera del alcance" in line]

    for write in ("Corregir preferencias", "resolver discrepancias", "publicar en el catálogo"):
        assert write in out_of_scope
    assert (
        "se carga con un script de instalación, que se puede repetir, y no cambia mientras se usa la aplicación"
        in MIGRATED_WRITES
    )
    assert "una sola vez" not in MIGRATED_WRITES

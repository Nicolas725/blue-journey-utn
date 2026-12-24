"""Borde de seguridad: qué puede hacer cada rol, preguntado directamente a PostgreSQL."""

import os

import psycopg
import pytest

SEED_CATALOG = ["albums", "musicians", "album_musicians", "styles", "album_styles", "album_relations"]
FIRST_COLUMN = {
    "albums": "id",
    "musicians": "id",
    "album_musicians": "album_id",
    "styles": "id",
    "album_styles": "album_id",
    "album_relations": "id",
    "listeners": "id",
    "personal_library": "listener_id",
    "proposals": "id",
    "audit_log": "id",
}
ROLE_URL = {"bj_mcp": "DATABASE_URL_MCP", "bj_api": "DATABASE_URL_API"}


def statement(verb: str, table: str) -> str:
    column = FIRST_COLUMN[table]
    return {
        "SELECT": f"SELECT * FROM {table}",
        "INSERT": f"INSERT INTO {table} DEFAULT VALUES",
        "UPDATE": f"UPDATE {table} SET {column} = {column}",
        "DELETE": f"DELETE FROM {table}",
        "TRUNCATE": f"TRUNCATE {table} CASCADE",
    }[verb]


def is_allowed(role: str, query: str) -> bool:
    """Ejecuta la consulta con el rol y la deshace. Otro error (p. ej. NOT NULL) ya pasó el control de permisos."""
    with psycopg.connect(os.environ[ROLE_URL[role]]) as connection:
        try:
            connection.execute(query)
        except psycopg.errors.InsufficientPrivilege:
            return False
        except psycopg.errors.IntegrityError:
            return True
        finally:
            connection.rollback()
    return True


def allowed_verbs(role: str, table: str) -> set[str]:
    return {
        verb
        for verb in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE")
        if is_allowed(role, statement(verb, table))
    }


@pytest.mark.parametrize("table", FIRST_COLUMN)
def test_bj_api_only_reads_the_domain(table: str) -> None:
    assert allowed_verbs("bj_api", table) == {"SELECT"}


@pytest.mark.parametrize("table", [*SEED_CATALOG, "listeners"])
def test_bj_mcp_cannot_modify_the_seed_catalog_nor_the_listeners(table: str) -> None:
    assert allowed_verbs("bj_mcp", table) == {"SELECT"}


def test_bj_mcp_writes_but_never_deletes_proposals() -> None:
    assert allowed_verbs("bj_mcp", "proposals") == {"SELECT", "INSERT", "UPDATE"}


def test_bj_mcp_can_only_add_rows_to_the_audit() -> None:
    assert allowed_verbs("bj_mcp", "audit_log") == {"SELECT", "INSERT"}


def test_bj_mcp_can_delete_only_from_the_personal_library() -> None:
    assert allowed_verbs("bj_mcp", "personal_library") == {"SELECT", "INSERT", "UPDATE", "DELETE"}


def test_only_bj_api_uses_the_langgraph_schema() -> None:
    create = "CREATE TABLE langgraph.probe (id int)"
    assert is_allowed("bj_api", create)
    assert not is_allowed("bj_mcp", create)


@pytest.mark.parametrize("role", ROLE_URL)
def test_application_roles_cannot_create_tables_in_public(role: str) -> None:
    assert not is_allowed(role, "CREATE TABLE public.probe (id int)")

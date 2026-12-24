"""El esquema completo de la spec: tablas, columnas y valores permitidos."""

import psycopg
import pytest

COLUMNS = {
    "albums": (
        "id title year label studio_or_session documentary_summary tracks cover_url mbid source_url source_license"
    ),
    "musicians": "id name main_instrument country mbid",
    "album_musicians": "album_id musician_id role instrument session_date",
    "styles": "id name family description",
    "album_styles": "album_id style_id is_main",
    "album_relations": "id source_album_id target_album_id type documentary_explanation source_url",
    "listeners": "id display_name level created_at",
    "personal_library": "listener_id album_id proposal_id listener_note added_at",
    "proposals": (
        "id listener_id operation_type status proposed_payload current_value proposed_value json_patch human_summary"
        " created_at resolved_at reviewed_by trace_id skill skill_version selected_ids"
    ),
    "audit_log": "id trace_id ts listener_id stage skill mcp_tool proposal_id reviewed_by detail",
}


def test_public_has_exactly_the_ten_tables_with_their_columns(admin: psycopg.Connection) -> None:
    rows = admin.execute(
        "SELECT table_name, array_agg(column_name::text) FROM information_schema.columns"
        " WHERE table_schema = 'public' GROUP BY table_name"
    ).fetchall()
    assert {table: set(columns) for table, columns in rows} == {
        table: set(columns.split()) for table, columns in COLUMNS.items()
    }


@pytest.fixture
def sample_rows(admin: psycopg.Connection):
    """Filas mínimas válidas, dentro de una transacción que siempre se deshace."""
    with admin.transaction(force_rollback=True):
        admin.execute(
            """
            INSERT INTO listeners (id, display_name, level) VALUES ('probe', 'Probe', 'beginner');
            INSERT INTO albums (id, title, year, label, documentary_summary, source_url)
                VALUES ('one', 'One', 1959, 'L', 'S', 'U'), ('two', 'Two', 1960, 'L', 'S', 'U');
            INSERT INTO musicians (id, name) VALUES ('player', 'Player');
            INSERT INTO styles (id, name, family) VALUES ('modal', 'Modal', 'jazz'), ('delta', 'Delta', 'blues');
            INSERT INTO album_styles VALUES ('one', 'modal', true);
            INSERT INTO album_relations (source_album_id, target_album_id, type, documentary_explanation, source_url)
                VALUES ('one', 'two', 'influence', 'E', 'U');
            """
        )
        yield


PROPOSAL = (
    "INSERT INTO proposals (id, listener_id, operation_type, status, proposed_payload, current_value, proposed_value,"
    " json_patch, human_summary, trace_id, skill, skill_version, selected_ids) VALUES"
    " ('{id}', 'probe', '{operation}', '{status}', '[]', '[]', '[]', '[]', 'S', gen_random_uuid(), 'k', '1.0.0',"
    " '{{one}}')"
)


@pytest.mark.parametrize("status", ["AWAITING_HUMAN_APPROVAL", "APPROVED", "COMMITTED", "CANCELLED_BY_HUMAN"])
@pytest.mark.parametrize("operation", ["add_to_library", "remove_from_library"])
def test_proposals_accept_the_contract_values(admin, sample_rows, operation: str, status: str) -> None:
    admin.execute(PROPOSAL.format(id="HITL-8F3A19C2", operation=operation, status=status))


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO listeners (id, display_name, level) VALUES ('x', 'X', 'expert')",
        "INSERT INTO styles (id, name, family) VALUES ('x', 'X', 'puente')",
        "INSERT INTO album_musicians VALUES ('one', 'player', 'lider', 'piano', NULL)",
        "INSERT INTO album_relations (source_album_id, target_album_id, type, documentary_explanation, source_url)"
        " VALUES ('two', 'one', 'influencia', 'E', 'U')",
        PROPOSAL.format(id="8F3A19C2", operation="add_to_library", status="APPROVED"),
        PROPOSAL.format(id="HITL-8F3A19C2", operation="rename", status="APPROVED"),
        PROPOSAL.format(id="HITL-8F3A19C2", operation="add_to_library", status="PENDING"),
    ],
)
def test_values_outside_the_contract_are_rejected(admin, sample_rows, statement: str) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        admin.execute(statement)


@pytest.mark.parametrize(
    "statement",
    [
        # Un segundo estilo principal para el mismo álbum
        "INSERT INTO album_styles VALUES ('one', 'delta', true)",
        # La misma relación, repetida
        "INSERT INTO album_relations (source_album_id, target_album_id, type, documentary_explanation, source_url)"
        " VALUES ('one', 'two', 'influence', 'otra', 'U')",
        # El mismo disco dos veces en la misma Biblioteca personal
        "INSERT INTO personal_library (listener_id, album_id) VALUES ('probe', 'one'), ('probe', 'one')",
    ],
)
def test_duplicates_are_rejected(admin, sample_rows, statement: str) -> None:
    with pytest.raises(psycopg.errors.UniqueViolation):
        admin.execute(statement)

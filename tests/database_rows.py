"""Lo que varios archivos de la suite leen directo de la base: la auditoría de una vuelta y los datos del dominio."""

import psycopg

ALL_COLUMNS = "trace_id::text, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail"


def audit_after_skill(admin: psycopg.Connection, columns: str = ALL_COLUMNS) -> list[tuple]:
    """Lo que registró la única vuelta del test después de cargar la skill, en orden."""
    stages = [stage for (stage,) in admin.execute("SELECT stage FROM audit_log ORDER BY id")]
    assert stages[:2] == ["INTENT_RECEIVED", "SKILL_LOADED"]
    return admin.execute(f"SELECT {columns} FROM audit_log ORDER BY id OFFSET 2").fetchall()


def domain_data(admin: psycopg.Connection) -> list[tuple]:
    return [
        *admin.execute("SELECT * FROM personal_library ORDER BY listener_id, album_id").fetchall(),
        *admin.execute("SELECT * FROM proposals").fetchall(),
    ]

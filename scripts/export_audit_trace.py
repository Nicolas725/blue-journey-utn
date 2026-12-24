"""Exporta toda la tabla `audit_log` a `docs/pruebas/audit_trace.jsonl`, una línea por fila.

Ver docs/contratos/errores-y-auditoria.md §10.

uv run python scripts/export_audit_trace.py
"""

import json
import sys
from pathlib import Path

from proof_kit import EVIDENCE_DIR, Output, Stack, StackError, use_utf8_console

AUDIT_TRACE = EVIDENCE_DIR / "audit_trace.jsonl"

# `detail` conserva solo lo que no tiene campo propio en el archivo.
AUDIT_LOG = """
SELECT to_char(ts AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"') AS ts, trace_id, stage, listener_id, skill,
       detail -> 'skill_version' AS skill_version, mcp_tool, proposal_id, detail -> 'selected_ids' AS selected_ids,
       reviewed_by, detail -> 'json_patch' AS json_patch,
       detail - 'skill_version' - 'selected_ids' - 'json_patch' AS detail
FROM audit_log
ORDER BY audit_log.ts, id
"""


def export_audit_trace(stack: Stack, output: Output, path: Path = AUDIT_TRACE) -> str:
    """Escribe el archivo, sin claves. Devuelve el mismo texto tal como salió de la base, sin ocultar nada."""
    rows = stack.query(AUDIT_LOG)
    text = "".join(f"{json.dumps(row, ensure_ascii=False)}\n" for row in rows)
    output.save(path, text)
    return text


def main() -> int:
    use_utf8_console()
    stack, output = Stack(), Output()
    try:
        output.hide_values_of(stack.environment())
        exported = export_audit_trace(stack, output)
    except StackError as error:
        output.say(str(error))
        return 1
    output.say(f"docs/pruebas/{AUDIT_TRACE.name}: {exported.count("\n")} filas")
    return 0


if __name__ == "__main__":
    sys.exit(main())

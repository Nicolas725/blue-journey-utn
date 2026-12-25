"""Prueba 1: solo las operaciones del agente aceptan cambios.

Con el MCP apagado, el agente responde `503`, la base queda intacta y las lecturas siguen.

Ver docs/contratos/webapp-y-pruebas.md §13.

uv run python scripts/proof_1_zero_blind_buttons.py
"""

from app.contracts.proposals import ApprovalRequest
from proof_kit import LISTENER, Proof, run_proof
from proof_kit.intents import ADD, RECOMMEND, REMOVE

# Sale de la tabla de escrituras de la hoja de ruta (sección 4) y de estas partes de la Entrega 1: 1.2 y 2.3.3
# (biblioteca editable y preferencias), 2.3.1 (alta inmediata y publicación) y 3.3 (políticas de escritura).
MIGRATED_WRITES = "\n".join(
    [
        "## Escrituras de la Entrega 1 y su destino en la Entrega 2",
        "",
        "La Entrega 1 fue un diseño, sin código: la segunda columna dice cómo iba a funcionar cada escritura.",
        "",
        "| Escritura | En la Entrega 1 | En la Entrega 2 | Con el MCP apagado |",
        "|---|---|---|---|",
        (
            "| Agregar a la Biblioteca personal | **Botón ciego**: alta inmediata, sin pasar por el agente "
            "| **Construida.** `POST /cowork/intent` → skill `add_to_library` → Propuesta con diff "
            "→ aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |"
        ),
        (
            "| Quitar de la Biblioteca personal | Implícita en la «biblioteca personal editable» "
            "| **Construida.** `POST /cowork/intent` → skill `remove_from_library` → Propuesta con diff "
            "→ aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |"
        ),
        "",
        (
            "Corregir preferencias, resolver discrepancias y publicar en el catálogo, que también estaban en la "
            "Entrega 1, quedan fuera del alcance. El Catálogo semilla se carga con un script de instalación, que se "
            "puede repetir, y no cambia mientras se usa la aplicación."
        ),
        "",
        (
            "El paso 1 comprueba que ninguna otra ruta acepta cambios. Lo que respondió cada pedido con el MCP apagado "
            "está en los pasos 3 y 4."
        ),
    ]
)

# Todas las tablas de `public`, también las que se agreguen. Un permiso sobre una sola columna cuenta como permiso.
# `DELETE`, `TRUNCATE` y `TRIGGER` existen solo sobre la tabla entera, y PostgreSQL los pregunta con otra función.
API_PERMISSIONS = """
SELECT t.table_name AS tabla, string_agg(p.permiso, ', ' ORDER BY p.orden) AS permisos
FROM information_schema.tables AS t
CROSS JOIN unnest(ARRAY['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE', 'REFERENCES', 'TRIGGER'])
    WITH ORDINALITY AS p (permiso, orden)
WHERE t.table_schema = 'public'
    AND CASE WHEN p.permiso IN ('DELETE', 'TRUNCATE', 'TRIGGER')
        THEN has_table_privilege('bj_api', format('%I.%I', t.table_schema, t.table_name), p.permiso)
        ELSE has_any_column_privilege('bj_api', format('%I.%I', t.table_schema, t.table_name), p.permiso)
    END
GROUP BY t.table_name
ORDER BY t.table_name
"""


def zero_blind_buttons(proof: Proof) -> None:
    proof.section("1. Solo las operaciones del agente aceptan cambios")
    check_only_the_agent_accepts_writes(proof)
    check_the_api_only_reads(proof)

    proof.section("2. Con el MCP encendido, el agente prepara una Propuesta")
    check_agent_status(proof, enabled=True)
    proof.wait_for_llm_quota()
    answer = proof.request("POST", "/cowork/intent", ADD.model_dump())
    proof.check_equal("El pedido de agregar responde `200`", answer.status_code, 200)
    proof.check_equal("La respuesta es una Propuesta", answer.json()["response_type"], "proposal")
    proposal = answer.json()["proposal"]
    proof.check_equal("La Propuesta espera la aprobación", proposal["status"], "AWAITING_HUMAN_APPROVAL")

    proof.note("**Estado de la base antes de apagar el MCP**")
    proof.show_listener_state()
    before = proof.snapshot("personal_library", "proposals")

    proof.section("3. MCP detenido: `docker compose stop mcp`")
    proof.stop("mcp")
    check_agent_is_off(proof, proposal["proposal_id"])
    proof.show_listener_state()
    proof.check_untouched(before)

    proof.section("4. MCP vivo pero apagado: `MCP_ENABLED=false`")
    proof.recreate("mcp", health_status=503, MCP_ENABLED="false")
    check_agent_is_off(proof, proposal["proposal_id"])
    check_direct_tool_call_is_rejected(proof, proposal["proposal_id"])
    check_there_is_no_direct_write(proof)
    proof.show_listener_state()
    proof.check_untouched(before)


def check_only_the_agent_accepts_writes(proof: Proof) -> None:
    """Cubre cualquier Botón ciego que figure en `/openapi.json`, sin conocer su ruta.

    Una ruta con `include_in_schema=False` no se ve desde acá: `tests/test_proof_1.py` recorre las reales de la API.
    """
    answer = proof.request("GET", "/openapi.json", listener=None, max_lines=10)
    proof.check_equal("La API publica sus rutas", answer.status_code, 200)
    writes = sorted(
        f"{method.upper()} {path}"
        for path, operations in answer.json()["paths"].items()
        for method in operations
        if method != "get"
    )
    proof.note(f"Rutas que no son `GET`: {code_list(writes)}")
    proof.note(
        "Los dos simuladores de proveedores que fallan (`POST /mock-llm/…` y `POST /mock-slow/…`) no figuran en "
        "`/openapi.json`. Existen solo con `DEMO_MODE=1` y no escriben datos."
    )
    outside = [write for write in writes if not write.partition(" ")[2].startswith("/cowork/")]
    proof.check(
        "Las únicas rutas que no son `GET` son las de `/cowork/*`",
        not outside,
        f"Aceptan cambios: {code_list(outside)}.",
    )


def check_the_api_only_reads(proof: Proof) -> None:
    """La API no podría escribir ni aunque una ruta lo intentara."""
    proof.note("`psql`: permisos de `bj_api`, el rol con el que se conecta la API, en las tablas de dominio")
    tables = proof.query(API_PERMISSIONS)
    writable = [f"`{table['tabla']}` ({table['permisos']})" for table in tables if table["permisos"] != "SELECT"]
    proof.check("`bj_api` puede leer las tablas de dominio", bool(tables), "No tiene permisos en ninguna.")
    proof.check(
        "`bj_api` solo puede leer las tablas de dominio",
        not writable,
        f"Tiene otros permisos en: {', '.join(writable)}.",
    )


def code_list(items: list[str]) -> str:
    return ", ".join(f"`{item}`" for item in items)


def check_agent_is_off(proof: Proof, pending_proposal: str) -> None:
    check_agent_status(proof, enabled=False)

    for path in ("/api/library", "/api/albums"):
        # El Catálogo semilla completo no entra en el reporte.
        read = proof.request("GET", path, max_lines=30)
        proof.check_equal(f"`GET {path}` sigue respondiendo", read.status_code, 200)

    for request, name in ((RECOMMEND, "recomendar"), (ADD, "agregar"), (REMOVE, "quitar")):
        answer = proof.request("POST", "/cowork/intent", request.model_dump())
        proof.check_error(f"El pedido de {name} queda bloqueado", answer, 503, "mcp_disabled")

    approval = ApprovalRequest(proposal_id=pending_proposal, approved=True, reviewed_by=LISTENER)
    answer = proof.request("POST", "/cowork/approve", approval.model_dump())
    proof.check_error("La aprobación de la Propuesta pendiente queda bloqueada", answer, 503, "mcp_disabled")


def check_agent_status(proof: Proof, *, enabled: bool) -> None:
    status = proof.request("GET", "/api/agent-status", listener=None)
    state = "encendido" if enabled else "apagado"
    proof.check_equal(f"El agente figura {state}", status.json(), {"mcp_enabled": enabled})


def check_direct_tool_call_is_rejected(proof: Proof, pending_proposal: str) -> None:
    """La segunda capa: el único proceso que escribe también se niega, aunque se saltee la API."""
    error = proof.call_tool("cancel_proposal", {"proposal_id": pending_proposal, "reviewed_by": LISTENER})
    proof.check("El servidor MCP rechaza una Tool llamada sin pasar por la API", "desactivado" in (error or ""))


def check_there_is_no_direct_write(proof: Proof) -> None:
    album = {"album_id": "a-love-supreme-1965"}
    for method, path, body in (
        ("POST", "/api/library", album),
        ("DELETE", "/api/library", None),
        ("DELETE", "/api/library/folk-singer-1964", None),
    ):
        answer = proof.request(method, path, body)
        exists = answer.status_code not in (404, 405)
        proof.check(f"No existe `{method} {path}`", not exists, f"Respondió `{answer.status_code}`.")


if __name__ == "__main__":
    run_proof(
        zero_blind_buttons,
        title="PRUEBA 1 — Cero Botones ciegos y apagado del MCP",
        evidence="PRUEBA_1_ZERO_BLIND_BUTTONS.md",
        intro=MIGRATED_WRITES,
    )

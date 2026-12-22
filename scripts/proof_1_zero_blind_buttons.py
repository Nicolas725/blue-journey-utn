"""Prueba 1: con el MCP apagado, el agente responde `503`, la base queda intacta y las lecturas siguen (contratos §13).

uv run python scripts/proof_1_zero_blind_buttons.py
"""

from app.contracts.cowork import Constraints, IntentRequest
from app.contracts.proposals import ApprovalRequest
from proof_kit import LISTENER, Proof, run_proof

# Sale de la tabla de escrituras de la hoja de ruta (sección 4) y de estas partes de la Entrega 1: 1.2 y 2.3.3
# (biblioteca editable y preferencias), 2.3.1 (alta inmediata y publicación) y 3.3 (políticas de escritura).
MIGRATED_WRITES = """
## Escrituras de la Entrega 1 y su destino en la Entrega 2

La Entrega 1 fue un diseño, sin código: la segunda columna dice cómo iba a funcionar cada escritura.

| Escritura | En la Entrega 1 | En la Entrega 2 | Con el MCP apagado |
|---|---|---|---|
| Agregar a la Biblioteca personal | **Botón ciego**: alta inmediata, sin pasar por el agente | **Construida.** `POST /cowork/intent` → skill `add_to_library` → Propuesta con diff → aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |
| Quitar de la Biblioteca personal | Implícita en la «biblioteca personal editable» | **Construida.** `POST /cowork/intent` → skill `remove_from_library` → Propuesta con diff → aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |
| Corregir preferencias (de inferida a declarada) | Corrección manual del Oyente | **Solo diseñada:** Propuesta con aprobación. El prototipo no guarda preferencias | No existe ningún endpoint que la haga |
| Resolver discrepancias entre fuentes | Rectificación de los datos del catálogo | **Solo diseñada:** Propuesta con aprobación. El Catálogo semilla no cambia mientras la aplicación corre | No existe ningún endpoint que la haga |
| Publicar en el catálogo compartido | Los validadores automáticos de la ingesta publicaban sin pasar por el agente | **Eliminada:** el Catálogo semilla se carga una sola vez, al instalar | No existe ningún endpoint que la haga |

Lo que respondió cada pedido en esta corrida está en los pasos 2 y 3.
""".strip()

RECOMMEND = IntentRequest(
    selected_ids=["kind-of-blue-1959"],
    current_view="album_detail",
    human_intent="recomendame discos parecidos a este",
    constraints=Constraints(max_recommendations=3),
)
ADD = IntentRequest(
    selected_ids=["a-love-supreme-1965"],
    current_view="catalog",
    human_intent="agregá los discos seleccionados a mi biblioteca",
    constraints=Constraints(),
)
REMOVE = IntentRequest(
    selected_ids=["folk-singer-1964"],
    current_view="personal_library",
    human_intent="quitá los discos seleccionados de mi biblioteca",
    constraints=Constraints(),
)


def zero_blind_buttons(proof: Proof) -> None:
    proof.section("1. Con el MCP encendido, el agente prepara una Propuesta")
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

    proof.section("2. MCP detenido: `docker compose stop mcp`")
    proof.stop("mcp")
    check_agent_is_off(proof, proposal["proposal_id"])
    proof.show_listener_state()
    proof.check_untouched(before)

    proof.section("3. MCP vivo pero apagado: `MCP_ENABLED=false`")
    proof.recreate("mcp", health_status=503, MCP_ENABLED="false")
    check_agent_is_off(proof, proposal["proposal_id"])
    check_direct_tool_call_is_rejected(proof, proposal["proposal_id"])
    check_there_is_no_direct_write(proof)
    proof.show_listener_state()
    proof.check_untouched(before)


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

"""Prueba 4: cada cambio se rastrea de punta a punta, el agente cambia de proveedor LLM y no hay claves expuestas.

uv run python scripts/proof_4_traceability_fallback.py   (docs/contratos/webapp-y-pruebas.md §13)
"""

import json
from pathlib import Path
from typing import Any

from app.agent.providers import PROVIDERS
from app.contracts.proposals import ApprovalRequest
from export_audit_trace import AUDIT_TRACE, export_audit_trace
from proof_kit import EVIDENCE_DIR, LISTENER, ROOT, Proof, StackError, run_proof
from proof_kit.anti_leak import (
    exposed_keys,
    files_meant_for_keys,
    filled_credentials,
    ignored_by_gitignore,
    versionable_files,
    versioned_files,
)
from proof_kit.intents import ADD, RECOMMEND
from proof_kit.output import as_json

# Los campos de cada línea del archivo exportado (docs/contratos/errores-y-auditoria.md §10).
TRACE_FIELDS = [
    "ts",
    "trace_id",
    "stage",
    "listener_id",
    "skill",
    "skill_version",
    "mcp_tool",
    "proposal_id",
    "selected_ids",
    "reviewed_by",
    "json_patch",
    "detail",
]
APPROVED_CHANGE = ["INTENT_RECEIVED", "SKILL_LOADED", "HITL_PROPOSAL_CREATED", "HITL_APPROVED", "MCP_TOOL_COMMITTED"]


def traceability_and_fallback(proof: Proof) -> None:
    check_fallback_to_groq(proof)
    check_fallback_to_openrouter(proof)
    check_exhausted_chain(proof)
    check_time_limit(proof)
    proof.restore()
    check_end_to_end_trace(proof)
    check_no_exposed_keys(proof)


# ---------- Proveedores LLM que fallan ----------


def check_provider_keys(proof: Proof) -> None:
    environment = proof.stack.environment()
    for variable, provider in (("GROQ_API_KEY", "Groq"), ("OPENROUTER_API_KEY", "OpenRouter")):
        if not environment.get(variable):
            raise StackError(f"Falta `{variable}` en `.env`: esta prueba necesita que conteste el {provider} real.")


def check_fallback_to_groq(proof: Proof) -> None:
    proof.section("1. Un proveedor responde `429`: el agente sigue con el siguiente")
    proof.note("El `429` es simulado: lo contesta `mock429`, un proveedor de prueba. Quien sigue es el Groq real.")
    proof.recreate("api", DEMO_MODE="1", FALLBACK_CHAIN="mock429,groq,openrouter,huggingface,ollama")
    proof.wait_for_llm_quota()
    check_rotation(proof, "mock429", "groq")


def check_fallback_to_openrouter(proof: Proof) -> None:
    proof.section("2. Groq responde `429`: contesta OpenRouter, el segundo proveedor real")
    proof.note(
        "El `429` de Groq es simulado: con `GROQ_BASE_URL`, el proveedor `groq` llama al mismo endpoint de prueba que "
        "`mock429`. Así no se gasta su cuota. OpenRouter es el servicio real."
    )
    simulated = PROVIDERS["mock429"].default_base_url
    proof.recreate("api", DEMO_MODE="1", FALLBACK_CHAIN="groq,openrouter", GROQ_BASE_URL=simulated)
    check_rotation(proof, "groq", "openrouter")


def check_rotation(proof: Proof, failed: str, following: str) -> None:
    answer = proof.request("POST", "/cowork/intent", RECOMMEND.model_dump())
    proof.check_equal("El pedido de Recomendación responde `200`", answer.status_code, 200)
    proof.check_equal("La respuesta trae Recomendaciones", answer.json()["response_type"], "recommendations")

    trail = proof.audit_trail(answer.json()["trace_id"])
    # Si el modelo tuvo que corregir su respuesta, hay dos llamadas: la segunda también empieza por el que falla.
    rotations = details(trail, "LLM_FALLBACK")
    expected = {"failed_provider": failed, "next_provider": following, "cause": "rate_limit", "status": 429}
    proof.check("Quedó registrada la rotación (`LLM_FALLBACK`)", bool(rotations))
    proof.check(
        f"Se rotó de `{failed}` a `{following}`",
        all(rotation == expected for rotation in rotations),
        f"Las rotaciones fueron `{rotations}`.",
    )
    answers = details(trail, "LLM_ANSWERED")
    proof.check(
        f"Contestó `{following}` (`LLM_ANSWERED`)",
        bool(answers) and all(answer["provider"] == following for answer in answers),
        f"Las respuestas fueron `{answers}`.",
    )
    proof.check(
        "La auditoría dice con qué modelo y cuántos tokens de entrada y de salida usó",
        all(answer["model"] and answer["input_tokens"] and answer["output_tokens"] for answer in answers),
        f"Las respuestas fueron `{answers}`.",
    )
    proof.check_equal(
        "Las Recomendaciones se entregaron bajo el mismo `trace_id`", trail[-1]["stage"], "RECOMMENDATIONS_DELIVERED"
    )


def details(trail: list[dict[str, Any]], stage: str) -> list[dict[str, Any]]:
    return [without_diagnostics(row["detail"]) for row in trail if row["stage"] == stage]


def without_diagnostics(detail: dict[str, Any]) -> dict[str, Any]:
    """El `detail` de un evento, sin la duración, la cuota y lo demás que cambia en cada corrida."""
    kept = {name: value for name, value in detail.items() if name != "diagnostics"}
    if "attempts" in kept:
        kept["attempts"] = [without_diagnostics(attempt) for attempt in kept["attempts"]]
    return kept


def check_exhausted_chain(proof: Proof) -> None:
    proof.section("3. No queda ningún proveedor: `503 llm_unavailable`")
    proof.recreate("api", DEMO_MODE="1", FALLBACK_CHAIN="mock429")
    answer = proof.request("POST", "/cowork/intent", RECOMMEND.model_dump())
    proof.check_error("El pedido se corta sin inventar una respuesta", answer, 503, "llm_unavailable")
    check_last_event(
        proof,
        answer.json()["detail"]["trace_id"],
        "LLM_UNAVAILABLE",
        {
            "reason": "chain_exhausted",
            "attempts": [{"provider": "mock429", "cause": "rate_limit", "status": 429}],
            "without_key": [],
        },
    )


def check_time_limit(proof: Proof) -> None:
    proof.section("4. El proveedor no contesta a tiempo: `503 time_limit`")
    proof.recreate("api", DEMO_MODE="1", FALLBACK_CHAIN="mockslow", TURN_TIMEOUT_SECONDS="2")
    answer = proof.request("POST", "/cowork/intent", RECOMMEND.model_dump())
    proof.check_error("La vuelta se corta al llegar al límite", answer, 503, "time_limit")
    check_last_event(
        proof, answer.json()["detail"]["trace_id"], "HARD_STOP", {"limit": "TURN_TIMEOUT_SECONDS", "seconds": 2}
    )


def check_last_event(proof: Proof, trace_id: str, stage: str, detail: dict[str, Any]) -> None:
    last = proof.audit_trail(trace_id)[-1]
    proof.check_equal(f"La auditoría cierra la vuelta con `{stage}`", last["stage"], stage)
    proof.check_equal(f"`{stage}` dice qué pasó", without_diagnostics(last["detail"]), detail)


# ---------- Trazabilidad de punta a punta ----------


def check_end_to_end_trace(proof: Proof) -> None:
    proof.section("5. Del pedido al cambio aplicado, con un solo `trace_id`")
    proof.wait_for_llm_quota()
    answer = proof.request("POST", "/cowork/intent", ADD.model_dump())
    proof.check_equal("El pedido de agregar responde `200`", answer.status_code, 200)
    proof.check_equal("La respuesta es una Propuesta", answer.json()["response_type"], "proposal")
    trace_id, proposal_id = answer.json()["trace_id"], answer.json()["proposal"]["proposal_id"]

    approval = ApprovalRequest(proposal_id=proposal_id, approved=True, reviewed_by=LISTENER)
    decision = proof.request("POST", "/cowork/approve", approval.model_dump())
    proof.check_equal("La aprobación responde `200`", decision.status_code, 200)
    proof.check_equal("El cambio quedó aplicado", decision.json()["status"], "COMMITTED")

    trace = [row for row in exported_audit_log(proof) if row["trace_id"] == trace_id]
    proof.note(f"**Las líneas de esta vuelta en `{AUDIT_TRACE.name}`**")
    proof.note(f"```json\n{'\n'.join(as_json(row) for row in trace)}\n```")
    chain = [row for row in trace if row["stage"] in APPROVED_CHANGE]
    proof.check_equal(f"La cadena está completa: `{' → '.join(APPROVED_CHANGE)}`", stages(chain), APPROVED_CHANGE)

    intent, loaded, created, approved, committed = chain
    proof.check("Toda la cadena es del mismo Oyente", all(row["listener_id"] == LISTENER for row in chain))
    for row in (intent, created, committed):
        proof.check_equal(f"`{row['stage']}` trae los `selected_ids`", row["selected_ids"], ADD.selected_ids)
    version = loaded["skill_version"]
    proof.check("`SKILL_LOADED` dice qué versión de la skill se usó", bool(version))
    for row in (created, committed):
        proof.check_equal(f"`{row['stage']}` trae la misma `skill_version`", row["skill_version"], version)
    for row in (created, approved, committed):
        proof.check_equal(f"`{row['stage']}` trae el `proposal_id`", row["proposal_id"], proposal_id)
    proof.check_equal("La Propuesta la creó `propose_add_to_library`", created["mcp_tool"], "propose_add_to_library")
    for row in (approved, committed):
        proof.check_equal(f"`{row['stage']}` dice qué MCP Tool la aplicó", row["mcp_tool"], "confirm_add_to_library")
        proof.check_equal(f"`{row['stage']}` dice quién la aprobó", row["reviewed_by"], LISTENER)
    proposed, applied = answer.json()["proposal"]["json_patch"], decision.json()["json_patch"]
    proof.check_equal("`HITL_PROPOSAL_CREATED` trae el JSON Patch de la Propuesta", created["json_patch"], proposed)
    proof.check_equal("`MCP_TOOL_COMMITTED` trae el JSON Patch aplicado", committed["json_patch"], applied)


def exported_audit_log(proof: Proof) -> list[dict[str, Any]]:
    proof.note("```bash\nuv run python scripts/export_audit_trace.py\n```")
    # El archivo ya las trae ocultas: se buscan en las filas tal como salieron de `audit_log`.
    proof.look_for_keys(AUDIT_TRACE.name, export_audit_trace(proof.stack, proof.output))
    [total] = proof.query("SELECT count(*) AS rows FROM audit_log")
    with AUDIT_TRACE.open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    proof.check_equal("El archivo tiene una línea por fila de `audit_log`", len(rows), total["rows"])
    proof.check("Todas traen los campos del contrato", all(list(row) == TRACE_FIELDS for row in rows))
    times = [row["ts"] for row in rows]
    proof.check("Están en orden cronológico", times == sorted(times))
    return rows


def stages(rows: list[dict[str, Any]]) -> list[str]:
    return [row["stage"] for row in rows]


# ---------- Auditoría anti-leak ----------


def check_no_exposed_keys(proof: Proof) -> None:
    proof.section("6. No hay claves expuestas")
    versioned = versioned_files(".env", "Credenciales")
    proof.check("`.env` y `Credenciales/` no están versionados", not versioned, listed(versioned))
    for path in (".env", "Credenciales/"):
        proof.check(f"`.gitignore` excluye `{path}`", ignored_by_gitignore(path))

    versionable = versionable_files()
    exposed = files_meant_for_keys(versionable)
    proof.check("Ningún otro archivo de claves está versionado o sin ignorar", not exposed, listed(exposed))
    filled = filled_credentials((ROOT / ".env.example").read_text(encoding="utf-8"))
    proof.check("`.env.example` no le da valor a ninguna credencial", not filled, listed(filled))

    # Así la búsqueda también pasa por este reporte. Después solo se le agregan estas verificaciones.
    proof.save_report()
    secrets = proof.secrets
    evidence = exposed_keys(evidence_files(), secrets=secrets)
    proof.note(
        f"Se buscaron tokens con forma de clave y el valor de las claves configuradas en esta computadora "
        f"({len(secrets)}). Si aparece una, se informa el archivo y la línea, nunca la clave."
    )
    proof.check("La evidencia de `docs/pruebas/` no contiene claves", not evidence, listed(evidence))
    others = exposed_keys((ROOT / path for path in versionable if (ROOT / path).is_file()), secrets=secrets)
    proof.check("Tampoco el resto de los archivos versionados o sin ignorar", not others, listed(others))


def evidence_files() -> list[Path]:
    return sorted(path for path in EVIDENCE_DIR.rglob("*") if path.is_file())


def listed(findings: list[str]) -> str:
    return f"Revisá: {', '.join(findings)}."


if __name__ == "__main__":
    run_proof(
        traceability_and_fallback,
        title="PRUEBA 4 — Trazabilidad de punta a punta, varios proveedores LLM y ninguna clave expuesta",
        evidence="PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md",
        check_first=check_provider_keys,
    )

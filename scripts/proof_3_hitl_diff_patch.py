"""Prueba 3: nada llega a la Biblioteca personal sin aprobación, y se aplica el mismo patch que se mostró.

uv run python scripts/proof_3_hitl_diff_patch.py   (docs/contratos.md §13)
"""

from datetime import datetime
from typing import Any, Literal

from httpx import Response
from jsonpatch import apply_patch

from app.contracts.cowork import Constraints, IntentRequest, View
from app.contracts.proposals import ApprovalRequest
from proof_kit import LISTENER, Proof, run_proof
from proof_kit.output import as_json

OTHER_LISTENER = "nicolas"

# Se agrega en el paso 1 y se quita en el paso 3.
ALBUM = "a-love-supreme-1965"
CANCELLED_ALBUM = "giant-steps-1960"

# Desde dónde se pide cada cambio y el texto fijo de su botón en la webapp (docs/contratos.md §12).
INTENTS: dict[Literal["add", "remove"], tuple[View, str]] = {
    "add": ("catalog", "agregá los discos seleccionados a mi biblioteca"),
    "remove": ("personal_library", "quitá los discos seleccionados de mi biblioteca"),
}

ALBUM_ROW = """
SELECT listener_id, album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = :'listener' AND album_id = :'album'
"""

PROPOSAL_ROW = """
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = :'proposal'
"""


def hitl_diff_and_patch(proof: Proof) -> None:
    proof.section("1. Alta aprobada")
    before = read_library(proof)
    added = propose(proof, "add", ALBUM)
    committed = approve(proof, added, before)
    check_added_row(proof, added, committed)

    proof.section(f"2. `{OTHER_LISTENER}` no puede aprobarla, y `{LISTENER}` la cancela")
    before = read_library(proof)
    cancelled = propose(proof, "add", CANCELLED_ALBUM)
    check_other_listener_is_rejected(proof, cancelled)
    cancel(proof, cancelled, before)

    proof.section("3. Baja aprobada")
    before = read_library(proof)
    removed = propose(proof, "remove", ALBUM)
    approve(proof, removed, before)
    rows = proof.query(ALBUM_ROW, listener=LISTENER, album=ALBUM)
    proof.check_equal(f"La fila de `{ALBUM}` ya no está", rows, [])

    proof.section("4. Una Propuesta resuelta no se aplica dos veces")
    # El álbum del paso 1 ya no está: si la aprobación se repitiera, volvería a aparecer.
    untouched = proof.snapshot("personal_library", "proposals")
    answer = decide(proof, added, approved=True)
    proof.check_error("Repetir la aprobación del paso 1 se rechaza", answer, 409, "proposal_already_resolved")
    proof.check_untouched(untouched)


# ---------- Fase 1: la Propuesta ----------


def propose(proof: Proof, operation: Literal["add", "remove"], album: str) -> dict[str, Any]:
    """Pide el cambio y verifica que el agente solo lo proponga. Devuelve la Propuesta."""
    adding = operation == "add"
    view, human_intent = INTENTS[operation]
    intent = IntentRequest(
        selected_ids=[album], current_view=view, human_intent=human_intent, constraints=Constraints()
    )
    untouched = proof.snapshot("personal_library")
    proof.wait_for_llm_quota()
    answer = proof.request("POST", "/cowork/intent", intent.model_dump())
    proof.check_equal("El pedido responde `200`", answer.status_code, 200)
    proof.check_equal("La respuesta es una Propuesta", answer.json()["response_type"], "proposal")
    proof.check_equal("Se muestra como tarjeta de diff", answer.json()["ui_component"], "HITL_DIFF_CARD")

    proposal = answer.json()["proposal"]
    proof.check_equal("La Propuesta espera la aprobación", proposal["status"], "AWAITING_HUMAN_APPROVAL")
    changes = [(diff["id"], diff["current_value"], diff["proposed_value"]) for diff in proposal["diffs"]]
    proof.check_equal(
        f"El diff muestra solo `{album}`, de `{as_json(not adding)}` a `{as_json(adding)}`",
        changes,
        [(album, not adding, adding)],
    )
    expected: dict[str, Any] = {"op": operation, "path": f"/library/{album}"}
    if adding:
        # La fecha se conoce recién al aprobar.
        expected["value"] = {
            **proposal["diffs"][0]["album"],
            "added_at": None,
            "proposal_id": proposal["proposal_id"],
        }
    proof.check_equal(f"El JSON Patch trae solo ese cambio, con `op: {operation}`", proposal["json_patch"], [expected])

    proof.note("**Antes de decidir, la Biblioteca personal sigue igual**")
    proof.show_listener_state()
    proof.check_untouched(untouched)
    return proposal


# ---------- Fase 2: la decisión ----------


def approve(proof: Proof, proposal: dict[str, Any], before: dict[str, Any]) -> dict[str, Any]:
    """Aprueba y verifica que el patch aplicado sea el que se mostró. Devuelve la respuesta."""
    answer = decide(proof, proposal, approved=True)
    proof.check_equal("La aprobación responde `200`", answer.status_code, 200)
    committed = answer.json()
    proof.check_equal("El cambio quedó aplicado", committed["status"], "COMMITTED")
    proof.check_equal(
        "Se aplicó el mismo JSON Patch que mostró la Propuesta, salvo `added_at`",
        without_dates(committed["json_patch"]),
        without_dates(proposal["json_patch"]),
    )

    after = read_library(proof)
    patched = apply_patch(before, committed["json_patch"])
    proof.note(
        "**La Biblioteca personal anterior con el JSON Patch de `COMMITTED` aplicado (`jsonpatch.apply_patch`)**\n\n"
        f"```json\n{as_json(patched)}\n```"
    )
    proof.check_equal("Da exactamente el `GET /api/library` posterior", patched, after)
    check_resolved(proof, proposal, "COMMITTED")
    return committed


def cancel(proof: Proof, proposal: dict[str, Any], before: dict[str, Any]) -> None:
    untouched = proof.snapshot("personal_library")
    answer = decide(proof, proposal, approved=False)
    proof.check_equal("La cancelación responde `200`", answer.status_code, 200)
    proof.check_equal("La respuesta es `CANCELLED_BY_HUMAN`", answer.json()["status"], "CANCELLED_BY_HUMAN")
    check_resolved(proof, proposal, "CANCELLED_BY_HUMAN")
    proof.check_untouched(untouched)
    proof.check_equal("`GET /api/library` responde lo mismo que antes del pedido", read_library(proof), before)


def check_other_listener_is_rejected(proof: Proof, proposal: dict[str, Any]) -> None:
    untouched = proof.snapshot("personal_library", "proposals")
    answer = decide(proof, proposal, approved=True, listener=OTHER_LISTENER)
    proof.check_error(f"La aprobación de `{OTHER_LISTENER}` se rechaza", answer, 403, "forbidden_listener")
    [row] = proof.query(PROPOSAL_ROW, proposal=proposal["proposal_id"])
    proof.check_equal("La Propuesta sigue pendiente", row["status"], "AWAITING_HUMAN_APPROVAL")
    proof.check_untouched(untouched)


def decide(proof: Proof, proposal: dict[str, Any], *, approved: bool, listener: str = LISTENER) -> Response:
    decision = ApprovalRequest(proposal_id=proposal["proposal_id"], approved=approved, reviewed_by=listener)
    return proof.request("POST", "/cowork/approve", decision.model_dump(), listener=listener)


# ---------- Lo que quedó guardado ----------


def read_library(proof: Proof) -> dict[str, Any]:
    answer = proof.request("GET", "/api/library")
    proof.check_equal("`GET /api/library` responde `200`", answer.status_code, 200)
    return answer.json()


def check_resolved(proof: Proof, proposal: dict[str, Any], status: str) -> None:
    [row] = proof.query(PROPOSAL_ROW, proposal=proposal["proposal_id"])
    proof.check_equal(f"En la base, la Propuesta quedó `{status}`", row["status"], status)
    proof.check_equal(f"La resolvió `{LISTENER}`", row["reviewed_by"], LISTENER)


def check_added_row(proof: Proof, proposal: dict[str, Any], committed: dict[str, Any]) -> None:
    rows = proof.query(ALBUM_ROW, listener=LISTENER, album=ALBUM)
    proof.check_equal(
        "La fila nueva tiene el `proposal_id` de la Propuesta",
        [row["proposal_id"] for row in rows],
        [proposal["proposal_id"]],
    )
    [operation] = committed["json_patch"]
    added_at = operation["value"]["added_at"]
    proof.check(
        "El `added_at` de `COMMITTED` es la fecha real de la fila",
        added_at is not None and datetime.fromisoformat(added_at) == datetime.fromisoformat(rows[0]["added_at"]),
        f"`COMMITTED` trajo `{added_at}`.",
    )


def without_dates(json_patch: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {**operation, "value": {**operation["value"], "added_at": None}} if "value" in operation else operation
        for operation in json_patch
    ]


if __name__ == "__main__":
    run_proof(
        hitl_diff_and_patch,
        title="PRUEBA 3 — Freno HITL, diff exacto y JSON Patch",
        evidence="PRUEBA_3_FRENO_HITL_DIFF.md",
    )

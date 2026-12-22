"""Prueba 2: el agente trabaja sobre lo que seleccionó el Oyente y carga como máximo una skill (contratos §13).

uv run python scripts/proof_2_contextual_skills.py
"""

from collections import Counter
from typing import Any

from app.contracts.cowork import Constraints, IntentRequest
from app.contracts.recommendations import Evidence
from proof_kit import Proof, markdown_table, run_proof

# Las dos selecciones que se comparan al final. Las dos están en la Biblioteca personal al empezar.
SELECTED = "kind-of-blue-1959"
OTHER_SELECTED = "folk-singer-1964"

RECOMMEND = IntentRequest(
    selected_ids=[SELECTED],
    current_view="album_detail",
    human_intent="recomendame discos parecidos a este",
    constraints=Constraints(max_recommendations=3),
)
REMOVE = IntentRequest(
    selected_ids=[OTHER_SELECTED],
    current_view="personal_library",
    human_intent="quitá los discos seleccionados de mi biblioteca",
    constraints=Constraints(),
)
SMALL_TALK = IntentRequest(
    selected_ids=[SELECTED],
    current_view="catalog",
    human_intent="hola, ¿cómo andás?",
    constraints=Constraints(),
)
TWO_REQUESTS = IntentRequest(
    selected_ids=[SELECTED],
    current_view="catalog",
    human_intent="recomendame y agregá a mi biblioteca",
    constraints=Constraints(),
)


def contextual_skills(proof: Proof) -> None:
    proof.section("1. Pedir Recomendaciones carga `recommend_albums`")
    recommendations = check_recommendations(proof)

    proof.section("2. Pedir un alta carga `add_to_library`")
    recommended = recommendations[0]["album_id"]
    proof.note(f"Se selecciona `{recommended}`, el primer disco que recomendó el agente en el paso 1.")
    add = IntentRequest(
        selected_ids=[recommended],
        current_view="recommendations",
        human_intent="agregá los discos seleccionados a mi biblioteca",
        constraints=Constraints(),
    )
    check_proposal(proof, add, skill="add_to_library", in_library_now=False)

    proof.section("3. Pedir una baja carga `remove_from_library`")
    check_proposal(proof, REMOVE, skill="remove_from_library", in_library_now=True)

    proof.section("4. Un texto sin disparadores no carga ninguna skill")
    check_no_skill(proof, SMALL_TALK, cause="none")

    proof.section("5. Un texto con disparadores de dos skills tampoco carga ninguna")
    check_no_skill(proof, TWO_REQUESTS, cause="ambiguous")

    proof.section("6. Los MCP Resources responden filtrados por `selected_ids`")
    check_filtered_resources(proof, recommendations)


def check_recommendations(proof: Proof) -> list[dict[str, Any]]:
    before = proof.snapshot("personal_library", "proposals")
    proof.wait_for_llm_quota()
    answer = ask(proof, RECOMMEND, response_type="recommendations")
    check_loaded_skills(proof, answer, RECOMMEND, ["recommend_albums"])

    recommendations = answer["recommendations"]
    maximum = RECOMMEND.constraints.max_recommendations
    proof.check(
        f"Hay entre 1 y {maximum} Recomendaciones",
        1 <= len(recommendations) <= maximum,
        f"Hubo {len(recommendations)}.",
    )
    for recommendation in recommendations:
        album_id = recommendation["album_id"]
        ends = {(path["evidence_path"][0], path["evidence_path"][-1]) for path in recommendation["evidence"]}
        proof.check_equal(f"Toda la evidencia de `{album_id}` lo une con `{SELECTED}`", ends, {(SELECTED, album_id)})

    library = proof.request("GET", "/api/library").json()["library"]
    repeated = [item["album_id"] for item in recommendations if item["album_id"] in library]
    proof.check_equal("Ningún disco recomendado está en la Biblioteca personal", repeated, [])
    proof.check_untouched(before)
    return recommendations


def check_proposal(proof: Proof, intent: IntentRequest, *, skill: str, in_library_now: bool) -> None:
    before = proof.snapshot("personal_library")
    proof.wait_for_llm_quota()
    answer = ask(proof, intent, response_type="proposal")
    check_loaded_skills(proof, answer, intent, [skill])

    proposal = answer["proposal"]
    proof.check_equal("La Propuesta espera la aprobación", proposal["status"], "AWAITING_HUMAN_APPROVAL")
    changes = [(diff["id"], diff["current_value"], diff["proposed_value"]) for diff in proposal["diffs"]]
    expected = [(album_id, in_library_now, not in_library_now) for album_id in intent.selected_ids]
    proof.check_equal("El diff tiene solo el álbum seleccionado", changes, expected)
    proof.show_listener_state()
    proof.check_untouched(before)


def check_no_skill(proof: Proof, intent: IntentRequest, *, cause: str) -> None:
    before = proof.snapshot("personal_library", "proposals")
    answer = ask(proof, intent, response_type="no_skill")
    proof.check_equal(f"La causa es `{cause}`", answer["cause"], cause)
    trail = check_loaded_skills(proof, answer, intent, [])
    outcome = [(row["stage"], row["detail"]) for row in trail[1:]]
    proof.check_equal(
        "Después del pedido, la vuelta solo registra `ROUTER_NO_SKILL` con su causa",
        outcome,
        [("ROUTER_NO_SKILL", {"cause": cause})],
    )
    proof.check_untouched(before)


def ask(proof: Proof, intent: IntentRequest, *, response_type: str) -> dict[str, Any]:
    # Las Recomendaciones entran enteras: su evidencia es parte de lo que se prueba.
    response = proof.request("POST", "/cowork/intent", intent.model_dump(), max_lines=300)
    proof.check_equal("El pedido responde `200`", response.status_code, 200)
    answer = response.json()
    proof.check_equal(f"La respuesta es `{response_type}`", answer["response_type"], response_type)
    return answer


def check_loaded_skills(
    proof: Proof, answer: dict[str, Any], intent: IntentRequest, expected: list[str]
) -> list[dict[str, Any]]:
    """Qué skills cargó esta vuelta según `audit_log`, y sobre qué selección."""
    trail = proof.audit_trail(answer["trace_id"])
    received = [row["detail"]["selected_ids"] for row in trail if row["stage"] == "INTENT_RECEIVED"]
    proof.check_equal("La auditoría registra la selección del Oyente", received, [intent.selected_ids])
    loaded = [row["skill"] for row in trail if row["stage"] == "SKILL_LOADED"]
    description = f"Hay un solo `SKILL_LOADED`, el de `{expected[0]}`" if expected else "No hay ningún `SKILL_LOADED`"
    proof.check_equal(description, loaded, expected)
    return trail


def check_filtered_resources(proof: Proof, recommendations: list[dict[str, Any]]) -> None:
    proof.note(
        "El agente lee `bluejourney://album/{album_id}/candidates` una vez por cada álbum de `selected_ids`. "
        f"Acá se lee el mismo Resource para la selección del paso 1 (`{SELECTED}`) y para otra (`{OTHER_SELECTED}`)."
    )
    paths = {album_id: read_candidates(proof, album_id) for album_id in (SELECTED, OTHER_SELECTED)}

    proof.note("**Cuántos caminos llevan a cada candidato, según el álbum seleccionado**")
    found = {album_id: Counter(path["album_id"] for path in rows) for album_id, rows in paths.items()}
    candidates = sorted(found[SELECTED] | found[OTHER_SELECTED])
    proof.note(
        markdown_table(
            [
                {"candidato": f"`{candidate}`"} | {f"`{album_id}`": found[album_id][candidate] for album_id in found}
                for candidate in candidates
            ]
        )
    )
    for album_id, other_id in ((SELECTED, OTHER_SELECTED), (OTHER_SELECTED, SELECTED)):
        only_here = found[album_id].keys() - found[other_id].keys()
        proof.check(f"`{album_id}` trae candidatos que `{other_id}` no trae", bool(only_here))

    delivered = {item["album_id"]: item["evidence"] for item in recommendations}
    from_resource = {
        album_id: [
            {field: path[field] for field in Evidence.model_fields}
            for path in paths[SELECTED]
            if path["album_id"] == album_id
        ]
        for album_id in delivered
    }
    proof.check(
        f"La evidencia que entregó el agente en el paso 1 es la del Resource de `{SELECTED}`, camino por camino",
        delivered == from_resource,
        "No coincide con lo que devuelve el Resource.",
    )


def read_candidates(proof: Proof, album_id: str) -> list[dict[str, Any]]:
    paths = proof.read_resource(f"bluejourney://album/{album_id}/candidates", max_lines=40)
    starts = {path["evidence_path"][0] for path in paths}
    proof.check_equal(f"Los {len(paths)} caminos salen de `{album_id}`", starts, {album_id})
    return paths


if __name__ == "__main__":
    run_proof(
        contextual_skills,
        title="PRUEBA 2 — Selección contextual y carga de skills",
        evidence="PRUEBA_2_SELECCION_Y_SKILL.md",
    )

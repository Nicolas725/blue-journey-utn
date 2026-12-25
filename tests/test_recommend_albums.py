"""Una Recomendación completa en la frontera HTTP: MCP, KAG, grafo y PostgreSQL reales; solo el LLM es un stub."""

import json
import uuid
from functools import partial
from typing import Any

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient

import database_rows
from database_rows import domain_data
from llm_stub import LlmStub

pytestmark = pytest.mark.usefixtures("mcp_url")

INTENT = {
    "selected_ids": ["kind-of-blue-1959"],
    "current_view": "album_detail",
    "human_intent": "recomendame discos parecidos a este",
    "constraints": {"max_recommendations": 3},
}
# Sin nombres, para que sirva con cualquier disco y cualquier selección.
EXPLANATION = "Se conecta con lo que elegiste, y es un buen disco para seguir."
ABOUT_COLTRANE = "Coltrane tocó el saxo tenor en Kind of Blue y seis años después grabó este disco como líder."


def ask(api: TestClient, listener_id: str = "ariel", **change: Any) -> httpx.Response:
    return api.post("/cowork/intent", headers={"X-Listener-Id": listener_id}, json=INTENT | change)


def picks(*album_ids: str, explanation: str = EXPLANATION) -> dict[str, Any]:
    """Una salida `RecommendOutput` del modelo."""
    return {
        "abstention": None,
        "recommendations": [{"album_id": album_id, "explanation": explanation} for album_id in album_ids],
    }


def declares_abstention(reason: str) -> dict[str, Any]:
    """Una salida `RecommendOutput` en la que el modelo dice que la evidencia no le alcanza."""
    return {"abstention": {"reason": reason}, "recommendations": []}


def context_sent(llm: LlmStub) -> dict[str, Any]:
    """Lo que recibió el modelo en el único pedido de la vuelta."""
    [context] = contexts_sent(llm)
    return context


def contexts_sent(llm: LlmStub) -> list[dict[str, Any]]:
    return [json.loads(request["messages"][-1]["content"]) for request in llm.requests]


def candidate_ids(llm: LlmStub) -> list[str]:
    return [candidate["album_id"] for candidate in context_sent(llm)["candidates"]]


audit_after_skill = partial(
    database_rows.audit_after_skill, columns="trace_id::text, stage, listener_id, skill, detail"
)


def add_to_library(admin: psycopg.Connection, listener_id: str, *album_ids: str) -> None:
    for album_id in album_ids:
        admin.execute("INSERT INTO personal_library (listener_id, album_id) VALUES (%s, %s)", [listener_id, album_id])


# ---------- Recomendaciones ----------


def test_the_model_picks_and_explains_and_the_code_attaches_the_evidence(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = domain_data(admin)
    llm.answers(picks("a-love-supreme-1965", explanation=ABOUT_COLTRANE))

    response = ask(api)

    assert response.status_code == 200
    body = response.json()
    trace_id = body.pop("trace_id")
    assert uuid.UUID(trace_id).version == 4
    [recommendation] = body.pop("recommendations")
    assert body == {"response_type": "recommendations", "skill": "recommend_albums"}

    evidence = recommendation.pop("evidence")
    assert recommendation == {
        "album_id": "a-love-supreme-1965",
        "title": "A Love Supreme",
        "artist": "John Coltrane",
        "explanation": ABOUT_COLTRANE,
    }
    assert [(path["connection_type"], path["evidence_path"]) for path in evidence] == [
        ("documentary_relation", ["kind-of-blue-1959", "a-love-supreme-1965"]),
        ("shared_musician", ["kind-of-blue-1959", "john-coltrane", "a-love-supreme-1965"]),
        ("same_style", ["kind-of-blue-1959", "jazz-modal", "a-love-supreme-1965"]),
    ]
    assert evidence[0]["source_url"] == "https://en.wikipedia.org/wiki/Kind_of_Blue"
    assert evidence[1]["source_url"].startswith("https://musicbrainz.org/release-group/")
    assert evidence[1]["detail"] == "John Coltrane: saxo tenor en Kind of Blue; voz y saxo tenor en A Love Supreme"

    assert audit_after_skill(admin) == [
        (trace_id, "RECOMMENDATIONS_DELIVERED", "ariel", "recommend_albums", {"album_ids": ["a-love-supreme-1965"]})
    ]
    assert domain_data(admin) == before


def test_the_order_of_the_model_is_kept(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("milestones-1958", "a-love-supreme-1965", "giant-steps-1960"))

    recommendations = ask(api).json()["recommendations"]

    assert [recommendation["title"] for recommendation in recommendations] == [
        "Milestones",
        "A Love Supreme",
        "Giant Steps",
    ]


# ---------- Lo que recibe el modelo ----------


def test_the_model_is_called_once_with_the_skill_and_a_strict_schema(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("a-love-supreme-1965"))

    ask(api)

    [request] = llm.requests
    assert llm.authorizations == ["Bearer stub-key"]
    assert request["model"] == "openai/gpt-oss-20b"
    assert request["temperature"] == 0.3
    assert request["max_completion_tokens"] == 1500
    assert request["reasoning_effort"] == "low"
    system, _ = request["messages"]
    assert system["role"] == "system"
    assert system["content"].startswith("# Recommend albums")
    assert "Validation criteria" in system["content"]
    assert "allowed_mcp_resources" not in system["content"]

    schema = request["response_format"]["json_schema"]
    assert (request["response_format"]["type"], schema["name"], schema["strict"]) == (
        "json_schema",
        "RecommendOutput",
        True,
    )
    # Lo que exige el modo estricto: todo obligatorio y nada de más, en cada objeto.
    for model in [schema["schema"], *schema["schema"]["$defs"].values()]:
        assert model["additionalProperties"] is False
        assert set(model["required"]) == set(model["properties"])


@pytest.mark.parametrize(("listener_id", "level"), [("ariel", "beginner"), ("nicolas", "intermediate")])
def test_the_model_receives_the_request_and_the_level_of_the_listener(
    api: TestClient, llm: LlmStub, listener_id: str, level: str
) -> None:
    llm.answers(picks("a-love-supreme-1965"))

    ask(api, listener_id, constraints={"max_recommendations": 2})

    context = context_sent(llm)
    assert context["listener_level"] == level
    assert context["human_intent"] == "recomendame discos parecidos a este"
    assert context["max_recommendations"] == 2
    [selected] = context["selected_albums"]
    assert (selected["id"], selected["title"]) == ("kind-of-blue-1959", "Kind of Blue")
    assert {"name": "Bill Evans", "role": "sideman", "instrument": "piano"} in selected["musicians"]


def test_the_model_receives_at_most_eight_candidates_with_the_closest_first(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("a-love-supreme-1965"))

    ask(api)

    candidates = context_sent(llm)["candidates"]
    assert len(candidates) == 8
    assert len({candidate["album_id"] for candidate in candidates}) == 8
    # Hay 12 discos a 1 salto: los de 2 no entran, y tampoco los que ya están en la selección o en la Biblioteca.
    assert {(candidate["hop"], candidate["matches"]) for candidate in candidates} == {(1, 1)}
    assert not {"kind-of-blue-1959", "folk-singer-1964"} & set(candidate_ids(llm))
    for candidate in candidates:
        assert candidate.keys() == {"album_id", "hop", "matches", "evidence"}
        assert {path["evidence_path"][0] for path in candidate["evidence"]} == {"kind-of-blue-1959"}
        assert {path["evidence_path"][-1] for path in candidate["evidence"]} == {candidate["album_id"]}


def test_the_model_reads_the_strongest_paths_and_the_listener_gets_them_all(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("milestones-1958"))

    [recommendation] = ask(api).json()["recommendations"]

    [milestones] = [
        candidate for candidate in context_sent(llm)["candidates"] if candidate["album_id"] == "milestones-1958"
    ]
    # Relación documentada, 4 músicos en común (Davis, Adderley, Chambers y Coltrane), estilo y sello.
    assert len(recommendation["evidence"]) == 7
    strongest = [{**path, "source_url": None} for path in recommendation["evidence"][:3]]
    assert [{**path, "source_url": None} for path in milestones["evidence"]] == strongest
    assert "source_url" not in milestones["evidence"][0]


def connections_sent(llm: LlmStub, album_id: str) -> list[tuple[str, str]]:
    """De qué álbum seleccionado sale cada camino de un candidato que leyó el modelo, y de qué tipo es."""
    [found] = [candidate for candidate in context_sent(llm)["candidates"] if candidate["album_id"] == album_id]
    return [(path["evidence_path"][0], path["connection_type"]) for path in found["evidence"]]


def test_the_model_does_not_read_a_bridge_from_an_album_that_connects_directly(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("blue-train-1957"))

    [recommendation] = ask(api).json()["recommendations"]

    assert connections_sent(llm, "blue-train-1957") == [("kind-of-blue-1959", "shared_musician")] * 2
    # El Oyente sigue viendo todos los caminos.
    assert [path["connection_type"] for path in recommendation["evidence"]] == [
        "shared_musician", "shared_musician", "bridge_musician", "bridge_musician",
    ]


def test_the_model_reads_a_bridge_from_an_album_without_a_direct_connection(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("moanin-1958"))

    ask(api, selected_ids=["milestones-1958", "a-love-supreme-1965"])

    assert {("milestones-1958", "same_style"), ("a-love-supreme-1965", "bridge_musician")} == set(
        connections_sent(llm, "moanin-1958")
    )


def test_the_heaviest_selection_fits_the_free_quota_of_the_provider(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("giant-steps-1960"))

    # De todas las selecciones de 5, la que arma el pedido más largo.
    # Groq corta en 8.000 tokens, con los 1.500 de salida.
    ask(
        api,
        selected_ids=[
            "a-love-supreme-1965", "blue-train-1957", "kind-of-blue-1959", "milestones-1958", "mingus-ah-um-1959",
        ],
        constraints={"max_recommendations": 5},
    )

    [request] = llm.requests
    characters = sum(len(message["content"]) for message in request["messages"])
    assert characters < 6500 * 3
    # Aun así, cada candidato conserva un camino por cada álbum seleccionado con el que conecta.
    for candidate in context_sent(llm)["candidates"]:
        assert len({path["evidence_path"][0] for path in candidate["evidence"]}) == candidate["matches"]


def test_a_candidate_two_hops_away_goes_after_the_closer_ones(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    # Con estos en la Biblioteca personal quedan menos de 8 a 1 salto, y se suma el que está a 2.
    add_to_library(admin, "ariel", "milestones-1958", "giant-steps-1960", "mingus-ah-um-1959", "maiden-voyage-1965",
                   "speak-no-evil-1966")
    llm.answers(picks("moanin-1958"))

    [recommendation] = ask(api).json()["recommendations"]

    candidates = context_sent(llm)["candidates"]
    assert [candidate["hop"] for candidate in candidates] == [1] * (len(candidates) - 1) + [2]
    assert candidates[-1]["album_id"] == "moanin-1958"
    assert {path["connection_type"] for path in recommendation["evidence"]} == {"bridge_musician"}


def test_the_library_of_another_listener_does_not_hide_candidates(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    add_to_library(admin, "lucas", "a-love-supreme-1965")
    llm.answers(picks("milestones-1958"))
    llm.answers(picks("milestones-1958"))

    ask(api, "ariel")
    assert "a-love-supreme-1965" in candidate_ids(llm)

    llm.requests.clear()
    ask(api, "lucas")
    assert "a-love-supreme-1965" not in candidate_ids(llm)


# ---------- Varios álbumes seleccionados ----------


def test_the_albums_that_connect_with_more_of_the_selection_go_first(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("mingus-ah-um-1959"))

    ask(api, selected_ids=["sunday-at-the-village-vanguard-1961", "brilliant-corners-1957"])

    assert [
        (candidate["album_id"], candidate["matches"], candidate["hop"])
        for candidate in context_sent(llm)["candidates"]
    ] == [
        ("mingus-ah-um-1959", 2, 1),
        ("speak-no-evil-1966", 2, 1),
        ("blue-train-1957", 2, 1),
        ("giant-steps-1960", 2, 1),
        ("milestones-1958", 2, 1),
        ("somethin-else-1958", 2, 1),
        # Está a 2 saltos de los dos, y va antes que uno a 1 salto de un solo seleccionado.
        ("a-love-supreme-1965", 2, 2),
        ("maiden-voyage-1965", 1, 1),
    ]


def test_without_albums_in_common_the_places_alternate_between_the_selected_ones(
    api: TestClient, llm: LlmStub
) -> None:
    llm.answers(picks("maiden-voyage-1965"))
    llm.answers(picks("maiden-voyage-1965"))

    ask(api, selected_ids=["sunday-at-the-village-vanguard-1961", "folk-singer-1964"])
    # El primero tiene 10 candidatos y el segundo, 4: quedan 4 y 4.
    assert candidate_ids(llm) == [
        "maiden-voyage-1965", "i-left-my-blues-in-san-francisco-1967",
        "mingus-ah-um-1959", "king-of-the-delta-blues-singers-1961",
        "speak-no-evil-1966", "midnight-blue-1963",
        "the-real-mccoy-1967", "moanin-in-the-moonlight-1959",
    ]

    llm.requests.clear()
    ask(api, selected_ids=["folk-singer-1964", "sunday-at-the-village-vanguard-1961"])
    assert candidate_ids(llm)[:2] == ["i-left-my-blues-in-san-francisco-1967", "maiden-voyage-1965"]


def test_the_turns_follow_the_order_of_the_selection_even_if_the_first_only_has_far_candidates(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    # Con estos en la Biblioteca personal, al primero solo le quedan candidatos a 2 saltos.
    add_to_library(admin, "ariel", "maiden-voyage-1965", "mingus-ah-um-1959", "speak-no-evil-1966",
                   "the-real-mccoy-1967", "brilliant-corners-1957")
    llm.answers(picks("a-love-supreme-1965"))

    ask(api, selected_ids=["sunday-at-the-village-vanguard-1961", "folk-singer-1964"])

    assert [(candidate["album_id"], candidate["hop"]) for candidate in context_sent(llm)["candidates"]][:4] == [
        ("a-love-supreme-1965", 2),
        ("i-left-my-blues-in-san-francisco-1967", 1),
        ("blue-train-1957", 2),
        ("king-of-the-delta-blues-singers-1961", 1),
    ]


def test_when_an_album_runs_out_the_others_fill_the_places(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("a-love-supreme-1965"))

    ask(api, selected_ids=["live-at-the-regal-1965", "kind-of-blue-1959"])

    assert candidate_ids(llm) == [
        "i-left-my-blues-in-san-francisco-1967", "a-love-supreme-1965",
        "moanin-in-the-moonlight-1959", "giant-steps-1960",
        # Live at the Regal no tiene más.
        "milestones-1958", "mingus-ah-um-1959", "sunday-at-the-village-vanguard-1961", "blue-train-1957",
    ]


def test_an_album_without_candidates_leaves_every_place_to_the_others(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    add_to_library(admin, "ariel", "moanin-in-the-moonlight-1959", "i-left-my-blues-in-san-francisco-1967")
    llm.answers(picks("a-love-supreme-1965"))

    ask(api, selected_ids=["live-at-the-regal-1965", "kind-of-blue-1959"])

    assert candidate_ids(llm) == [
        "a-love-supreme-1965", "giant-steps-1960", "milestones-1958", "mingus-ah-um-1959",
        "sunday-at-the-village-vanguard-1961", "blue-train-1957", "brilliant-corners-1957", "somethin-else-1958",
    ]


def test_the_same_request_builds_the_same_list(api: TestClient, llm: LlmStub) -> None:
    selected_ids = ["kind-of-blue-1959", "king-of-the-delta-blues-singers-1961", "sunday-at-the-village-vanguard-1961"]
    llm.answers(picks("milestones-1958"))
    llm.answers(picks("milestones-1958"))

    ask(api, selected_ids=selected_ids)
    ask(api, selected_ids=selected_ids)

    first, second = (request["messages"][1]["content"] for request in llm.requests)
    assert first == second
    # Y con 3 seleccionados, el que conecta con todos va antes que los que conectan con 2.
    matches = [(candidate["album_id"], candidate["matches"]) for candidate in json.loads(first)["candidates"]]
    assert matches[:2] == [("milestones-1958", 3), ("mingus-ah-um-1959", 3)]
    assert {count for _, count in matches[2:]} == {2}


def test_an_album_in_common_brings_the_paths_of_both_to_the_model_and_to_the_listener(
    api: TestClient, llm: LlmStub
) -> None:
    llm.answers(picks("mingus-ah-um-1959"))

    [recommendation] = ask(
        api, selected_ids=["kind-of-blue-1959", "king-of-the-delta-blues-singers-1961"]
    ).json()["recommendations"]

    [mingus] = [
        candidate for candidate in context_sent(llm)["candidates"] if candidate["album_id"] == "mingus-ah-um-1959"
    ]
    assert mingus["matches"] == 2
    for evidence in (mingus["evidence"], recommendation["evidence"]):
        assert [path["evidence_path"][0] for path in evidence[:2]] == [
            "kind-of-blue-1959", "king-of-the-delta-blues-singers-1961",
        ]
        assert {path["evidence_path"][-1] for path in evidence} == {"mingus-ah-um-1959"}


# ---------- Abstención ----------


def test_without_candidates_it_abstains_without_calling_the_model(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    add_to_library(admin, "ariel", "moanin-in-the-moonlight-1959", "i-left-my-blues-in-san-francisco-1967")
    before = domain_data(admin)

    response = ask(api, selected_ids=["live-at-the-regal-1965"])

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "response_type": "abstention",
        "trace_id": body["trace_id"],
        "skill": "recommend_albums",
        "reason": "no_candidates",
        "message": "No encontré en el Catálogo semilla discos con evidencia que los conecte con tu selección.",
    }
    assert llm.requests == []
    assert audit_after_skill(admin) == [
        (body["trace_id"], "ABSTENTION", "ariel", "recommend_albums", {"reason": "no_candidates"})
    ]
    assert domain_data(admin) == before


def test_when_the_model_abstains_the_listener_reads_its_reason(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = domain_data(admin)
    llm.answers(declares_abstention("Ninguno de estos discos es más blusero que el que elegiste."))

    response = ask(api)

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "response_type": "abstention",
        "trace_id": body["trace_id"],
        "skill": "recommend_albums",
        "reason": "llm_abstained",
        "message": "Ninguno de estos discos es más blusero que el que elegiste.",
    }
    assert len(llm.requests) == 1
    assert audit_after_skill(admin) == [
        (body["trace_id"], "ABSTENTION", "ariel", "recommend_albums", {"reason": "llm_abstained"})
    ]
    assert domain_data(admin) == before


# ---------- Validación y corrección ----------


def test_the_model_can_correct_itself_once(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    llm.answers(picks("thriller-1982"))
    llm.answers(picks("a-love-supreme-1965"))

    body = ask(api).json()

    assert body["response_type"] == "recommendations"
    assert [recommendation["album_id"] for recommendation in body["recommendations"]] == ["a-love-supreme-1965"]

    # La corrección lleva el mismo contexto, más lo que contestó y qué estuvo mal.
    first, second = contexts_sent(llm)
    correction = second.pop("correction")
    assert second == first
    assert json.loads(correction["rejected_answer"]) == picks("thriller-1982")
    assert "thriller-1982" in correction["error"]

    [failed, delivered] = audit_after_skill(admin)
    assert failed == (
        body["trace_id"],
        "VALIDATION_FAILED",
        "ariel",
        "recommend_albums",
        {"attempt": 1, "error": correction["error"]},
    )
    assert delivered[1] == "RECOMMENDATIONS_DELIVERED"


def test_a_null_character_in_the_reason_does_not_break_the_turn(api: TestClient, llm: LlmStub) -> None:
    llm.answers(declares_abstention("No me\x00 alcanza."))

    assert ask(api).json()["reason"] == "llm_abstained"


def test_the_correction_can_be_an_abstention(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    llm.answers(picks())
    llm.answers(declares_abstention("La evidencia no me alcanza."))

    body = ask(api).json()

    assert (body["reason"], body["message"]) == ("llm_abstained", "La evidencia no me alcanza.")
    assert [row[1] for row in audit_after_skill(admin)] == ["VALIDATION_FAILED", "ABSTENTION"]


def test_after_two_invalid_answers_it_abstains(api: TestClient, admin: psycopg.Connection, llm: LlmStub) -> None:
    before = domain_data(admin)
    llm.answers(picks("thriller-1982"))
    llm.answers(picks("a-love-supreme-1965", "a-love-supreme-1965"))
    # Si hubiera una tercera llamada, recibiría esta.
    llm.answers(picks("a-love-supreme-1965"))

    response = ask(api)

    assert response.status_code == 200
    body = response.json()
    assert body == {
        "response_type": "abstention",
        "trace_id": body["trace_id"],
        "skill": "recommend_albums",
        "reason": "validation_failed",
        "message": "No pude armar una respuesta que se apoye en la evidencia del Catálogo semilla. Probá de nuevo.",
    }
    assert len(llm.requests) == 2
    [first, second, abstention] = audit_after_skill(admin)
    assert [(row[1], row[4]["attempt"]) for row in (first, second)] == [
        ("VALIDATION_FAILED", 1),
        ("VALIDATION_FAILED", 2),
    ]
    assert "thriller-1982" in first[4]["error"]
    assert "a-love-supreme-1965" in second[4]["error"]
    assert abstention[1:] == ("ABSTENTION", "ariel", "recommend_albums", {"reason": "validation_failed"})
    assert domain_data(admin) == before


@pytest.mark.parametrize(
    ("output", "error"),
    [
        pytest.param(picks("a-love-supreme-1965", "thriller-1982"), "thriller-1982", id="an invented album"),
        pytest.param(picks("folk-singer-1964"), "folk-singer-1964", id="an album already in the library"),
        pytest.param(picks("a-love-supreme-1965", "a-love-supreme-1965"), "repeated", id="a repeated album"),
        pytest.param(
            picks("a-love-supreme-1965", "milestones-1958", "giant-steps-1960", "mingus-ah-um-1959"),
            "at most 3",
            id="too many",
        ),
        pytest.param(picks(), "exactly one", id="neither abstention nor result"),
        pytest.param(
            picks("a-love-supreme-1965") | {"abstention": {"reason": "No me alcanza."}},
            "exactly one",
            id="abstention and result",
        ),
        pytest.param(declares_abstention("  "), "reason", id="an abstention without a reason"),
        pytest.param(picks("a-love-supreme-1965", explanation=" \n"), "empty", id="an empty explanation"),
        pytest.param(picks("a-love-supreme-1965", explanation="a" * 401), "400", id="a long explanation"),
        pytest.param('{"abstention": null, "recommendations": [{"album_id": "a-lo', "JSON", id="truncated json"),
        pytest.param("", "JSON", id="an empty answer"),
        pytest.param("\x00", "JSON", id="a null character"),
        pytest.param(picks("thriller\x00"), "thriller", id="a null character inside an id"),
        pytest.param({"recommendations": "a-love-supreme-1965"}, "recommendations", id="another shape"),
        pytest.param(picks("a-love-supreme-1965") | {"source_url": "https://x"}, "source_url", id="an extra field"),
    ],
)
def test_an_invalid_output_is_audited_and_sent_back_to_the_model(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, output: Any, error: str
) -> None:
    llm.answers(output)
    llm.answers(picks("milestones-1958"))

    body = ask(api).json()

    assert [recommendation["album_id"] for recommendation in body["recommendations"]] == ["milestones-1958"]
    [failed, _] = audit_after_skill(admin)
    assert (failed[1], failed[4]["attempt"]) == ("VALIDATION_FAILED", 1)
    assert error in failed[4]["error"]
    assert contexts_sent(llm)[1]["correction"]["error"] == failed[4]["error"]


def test_the_limits_themselves_are_valid(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("a-love-supreme-1965", "milestones-1958", "giant-steps-1960", explanation="a" * 400))

    assert len(ask(api).json()["recommendations"]) == 3
    assert len(llm.requests) == 1


# ---------- Control de nombres ----------


@pytest.fixture
def name_control(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("NAME_CONTROL_ENABLED", "true")


ON_BLUE_TRAIN = "Coltrane tocó en Kind of Blue y lideró Blue Train, donde también toca Cannonball Adderley."


def test_the_name_control_is_off_unless_it_is_configured(api: TestClient, llm: LlmStub) -> None:
    llm.answers(picks("blue-train-1957", explanation=ON_BLUE_TRAIN))

    [recommendation] = ask(api).json()["recommendations"]

    assert recommendation["explanation"] == ON_BLUE_TRAIN
    assert len(llm.requests) == 1


@pytest.mark.usefixtures("name_control")
def test_a_musician_the_direct_evidence_does_not_name_is_sent_back_and_can_be_corrected(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    # Cannonball toca en Kind of Blue, no en Blue Train. En la evidencia solo está en un camino de 2 saltos.
    llm.answers(picks("blue-train-1957", explanation=ON_BLUE_TRAIN))
    llm.answers(picks("blue-train-1957", explanation="Coltrane tocó en Kind of Blue y lideró Blue Train."))

    body = ask(api).json()

    assert [item["explanation"] for item in body["recommendations"]] == [
        "Coltrane tocó en Kind of Blue y lideró Blue Train."
    ]
    [failed, delivered] = audit_after_skill(admin)
    assert (failed[1], failed[4]["attempt"]) == ("VALIDATION_FAILED", 1)
    assert 'recommendations.0.explanation names "Cannonball Adderley"' in failed[4]["error"]
    assert "Coltrane" not in failed[4]["error"]
    assert contexts_sent(llm)[1]["correction"]["error"] == failed[4]["error"]
    assert delivered[1] == "RECOMMENDATIONS_DELIVERED"


@pytest.mark.usefixtures("name_control")
def test_after_two_explanations_with_a_name_that_is_not_supported_it_abstains(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    before = domain_data(admin)
    # Milestones es de Columbia.
    llm.answers(picks("milestones-1958", explanation="Milestones es un disco de Blue Note con Coltrane."))
    llm.answers(picks("milestones-1958", explanation="Con Coltrane, y grabado para el sello Blue Note."))

    body = ask(api).json()

    assert (body["response_type"], body["reason"]) == ("abstention", "validation_failed")
    assert len(llm.requests) == 2
    *failures, abstention = audit_after_skill(admin)
    assert [(row[1], row[4]["attempt"]) for row in failures] == [("VALIDATION_FAILED", 1), ("VALIDATION_FAILED", 2)]
    for row in failures:
        assert 'names "Blue Note"' in row[4]["error"]
    assert abstention[1] == "ABSTENTION"
    assert domain_data(admin) == before


@pytest.mark.usefixtures("name_control")
@pytest.mark.parametrize(
    ("album_id", "explanation", "named"),
    [
        pytest.param("milestones-1958", "También toca Tyner.", "Tyner", id="a surname"),
        pytest.param("milestones-1958", "También toca Jones.", "Jones", id="a surname nobody allowed has"),
        pytest.param("milestones-1958", "También toca MCCÓY TYNER.", "McCoy Tyner", id="capitals and accents"),
        pytest.param("milestones-1958", "Es del sello impulse.", "Impulse!", id="a label without its sign"),
        pytest.param("milestones-1958", "Se parece a Moanin'.", "Moanin'", id="a title"),
        pytest.param(
            "milestones-1958",
            "Se parece a Moanin' in the Moonlight.",
            "Moanin' in the Moonlight",
            id="a title that contains another",
        ),
        # Están en la ficha de Kind of Blue, pero la evidencia de A Love Supreme no los nombra.
        pytest.param("a-love-supreme-1965", "Bill Evans los une.", "Bill Evans", id="a sideman of a selected one"),
        pytest.param("a-love-supreme-1965", "Los dos son de Columbia.", "Columbia", id="the label of a selected one"),
    ],
)
def test_the_error_says_which_name_is_not_supported(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub, album_id: str, explanation: str, named: str
) -> None:
    llm.answers(picks(album_id, explanation=explanation))
    llm.answers(picks(album_id))

    assert ask(api).json()["response_type"] == "recommendations"

    [failed, _] = audit_after_skill(admin)
    assert failed[4]["error"].count(" names ") == 1
    assert f"names {json.dumps(named)}," in failed[4]["error"]


@pytest.mark.usefixtures("name_control")
@pytest.mark.parametrize(
    ("selected_id", "album_id", "explanation"),
    [
        # Comparten a Elvin Jones: alcanza con él, aunque haya otros tres Jones en el Catálogo semilla.
        pytest.param("a-love-supreme-1965", "the-real-mccoy-1967", "Jones toca en los dos.", id="a shared surname"),
        pytest.param(
            "king-of-the-delta-blues-singers-1961",
            "moanin-in-the-moonlight-1959",
            "Moanin' in the Moonlight sigue el camino de King of the Delta Blues Singers.",
            id="titles that contain another title or a surname",
        ),
        pytest.param(
            "kind-of-blue-1959", "a-love-supreme-1965", "De Miles Davis a John Coltrane.", id="the main artists"
        ),
        pytest.param("kind-of-blue-1959", "milestones-1958", "Los dos son de COLUMBIA.", id="a label in the evidence"),
    ],
)
def test_the_supported_names_are_delivered(
    api: TestClient, llm: LlmStub, selected_id: str, album_id: str, explanation: str
) -> None:
    llm.answers(picks(album_id, explanation=explanation))

    [recommendation] = ask(api, selected_ids=[selected_id]).json()["recommendations"]

    assert recommendation["explanation"] == explanation
    assert len(llm.requests) == 1


@pytest.mark.usefixtures("name_control")
def test_the_names_of_a_bridge_are_supported_when_nothing_closer_connects_the_albums(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    # Con estos en la Biblioteca personal entra Moanin', que solo se conecta con Kind of Blue a 2 saltos.
    add_to_library(admin, "ariel", "milestones-1958", "giant-steps-1960", "mingus-ah-um-1959", "maiden-voyage-1965",
                   "speak-no-evil-1966")
    bridge = "Paul Chambers tocó en Kind of Blue y en Blue Train, y Lee Morgan, en Blue Train y en Moanin'."
    llm.answers(picks("moanin-1958", explanation=bridge))

    [recommendation] = ask(api).json()["recommendations"]

    assert recommendation["explanation"] == bridge
    assert len(llm.requests) == 1


@pytest.mark.usefixtures("name_control")
def test_a_bridge_supports_its_names_even_if_another_selected_album_connects_directly(
    api: TestClient, llm: LlmStub
) -> None:
    # Moanin' comparte estilo con Milestones, y con A Love Supreme solo se conecta por un puente.
    both = "Es hard bop como Milestones. Lee Morgan toca ahí, y en Blue Train con Coltrane, el de A Love Supreme."
    llm.answers(picks("moanin-1958", explanation=both))

    [recommendation] = ask(api, selected_ids=["milestones-1958", "a-love-supreme-1965"]).json()["recommendations"]

    assert recommendation["explanation"] == both
    assert len(llm.requests) == 1


# ---------- El proveedor y los checkpoints ----------


def test_a_failing_provider_is_an_error_of_the_contract_and_is_not_retried(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    llm.responds(429, {"error": {"message": "rate limit", "type": "rate_limit_exceeded"}})
    before = domain_data(admin)

    response = ask(api)

    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["reason"] == "llm_unavailable"
    assert uuid.UUID(detail["trace_id"]).version == 4
    assert len(llm.requests) == 1
    assert "stub-key" not in response.text
    assert domain_data(admin) == before


def test_the_graph_leaves_its_checkpoints_in_the_langgraph_schema(
    api: TestClient, admin: psycopg.Connection, llm: LlmStub
) -> None:
    llm.answers(picks("a-love-supreme-1965"))

    trace_id = ask(api).json()["trace_id"]

    [saved] = admin.execute("SELECT count(*) FROM langgraph.checkpoints WHERE thread_id = %s", [trace_id]).fetchone()
    assert saved > 0
    in_public = admin.execute("SELECT FROM pg_tables WHERE schemaname = 'public' AND tablename LIKE 'checkpoint%'")
    assert in_public.rowcount == 0

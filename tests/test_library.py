"""La Biblioteca personal en la frontera HTTP: `GET /api/library`, el documento base del JSON Patch."""

import psycopg
import pytest
from fastapi.testclient import TestClient


def library_for(api: TestClient, listener_id: str) -> dict:
    response = api.get("/api/library", headers={"X-Listener-Id": listener_id})
    assert response.status_code == 200
    return response.json()


def test_the_library_is_a_map_by_album_id_with_the_fields_of_the_contract(
    api: TestClient, admin: psycopg.Connection
) -> None:
    admin.execute("UPDATE personal_library SET added_at = '2026-12-20T07:00:00-03:00' WHERE listener_id = 'ariel'")

    assert library_for(api, "ariel") == {
        "library": {
            "kind-of-blue-1959": {
                "title": "Kind of Blue",
                "artist": "Miles Davis",
                "added_at": "2026-12-20T10:00:00Z",
                "proposal_id": None,
            },
            "folk-singer-1964": {
                "title": "Folk Singer",
                "artist": "Muddy Waters",
                "added_at": "2026-12-20T10:00:00Z",
                "proposal_id": None,
            },
        }
    }


def test_the_artist_joins_every_leader_and_nobody_else(api: TestClient, admin: psycopg.Connection) -> None:
    admin.execute(
        "UPDATE album_musicians SET role = 'leader' WHERE album_id = 'kind-of-blue-1959' AND musician_id = 'bill-evans'"
    )
    assert library_for(api, "ariel")["library"]["kind-of-blue-1959"]["artist"] == "Bill Evans & Miles Davis"


def test_each_listener_receives_only_their_own_library(api: TestClient, admin: psycopg.Connection) -> None:
    admin.execute(
        """
        INSERT INTO proposals (id, listener_id, operation_type, status, proposed_payload, current_value, proposed_value,
                               json_patch, human_summary, trace_id, skill, skill_version, selected_ids)
        VALUES ('HITL-8F3A19C2', 'lucas', 'add_to_library', 'COMMITTED', '[]', '[]', '[]', '[]', 'Agregar Giant Steps.',
                gen_random_uuid(), 'add_to_library', '1.0.0', '{giant-steps-1960}')
        """
    )
    admin.execute(
        """
        INSERT INTO personal_library (listener_id, album_id, proposal_id)
        VALUES ('lucas', 'giant-steps-1960', 'HITL-8F3A19C2')
        """
    )
    admin.execute("DELETE FROM personal_library WHERE listener_id = 'nicolas'")

    assert library_for(api, "ariel")["library"].keys() == {"kind-of-blue-1959", "folk-singer-1964"}
    lucas = library_for(api, "lucas")["library"]
    assert lucas.keys() == {"kind-of-blue-1959", "folk-singer-1964", "giant-steps-1960"}
    assert lucas["giant-steps-1960"]["proposal_id"] == "HITL-8F3A19C2"
    assert library_for(api, "nicolas") == {"library": {}}


def test_without_a_known_listener_there_is_no_library(api: TestClient) -> None:
    for headers in ({}, {"X-Listener-Id": "oyente-demo"}):
        response = api.get("/api/library", headers=headers)
        assert response.status_code == 400
        assert response.json()["detail"]["reason"] == "unknown_listener"


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("path", ["/api/library", "/api/library/kind-of-blue-1959"])
def test_nobody_can_write_the_library_through_rest(api: TestClient, method: str, path: str) -> None:
    before = library_for(api, "ariel")

    response = api.request(method, path, headers={"X-Listener-Id": "ariel"}, json={"album_id": "giant-steps-1960"})

    assert response.status_code in {404, 405}
    assert library_for(api, "ariel") == before


def test_everything_under_api_is_read_only(api: TestClient) -> None:
    paths = {path: item for path, item in api.get("/openapi.json").json()["paths"].items() if path.startswith("/api/")}
    assert "/api/library" in paths
    assert {path: set(item) for path, item in paths.items()} == {path: {"get"} for path in paths}

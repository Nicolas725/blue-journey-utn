"""El Catálogo semilla en la frontera HTTP: `GET /api/albums` y el Oyente que lo pide."""

import psycopg
import pytest
from fastapi.testclient import TestClient


@pytest.mark.parametrize("headers", [{}, {"X-Listener-Id": ""}, {"X-Listener-Id": "oyente-demo"}])
def test_without_a_known_listener_the_catalog_answers_unknown_listener(api: TestClient, headers: dict) -> None:
    response = api.get("/api/albums", headers=headers)
    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail.keys() == {"reason", "message", "trace_id"}
    assert detail["reason"] == "unknown_listener"
    assert "Selector de Oyente" in detail["message"]
    assert detail["trace_id"] is None


SEED_CATALOG = [
    # jazz
    ("blue-train-1957", "John Coltrane", "jazz"),
    ("brilliant-corners-1957", "Thelonious Monk", "jazz"),
    ("milestones-1958", "Miles Davis", "jazz"),
    ("moanin-1958", "Art Blakey", "jazz"),
    ("somethin-else-1958", "Cannonball Adderley", "jazz"),
    ("kind-of-blue-1959", "Miles Davis", "jazz"),
    ("mingus-ah-um-1959", "Charles Mingus", "jazz"),
    ("giant-steps-1960", "John Coltrane", "jazz"),
    ("sunday-at-the-village-vanguard-1961", "Bill Evans", "jazz"),
    ("a-love-supreme-1965", "John Coltrane", "jazz"),
    ("maiden-voyage-1965", "Herbie Hancock", "jazz"),
    ("speak-no-evil-1966", "Wayne Shorter", "jazz"),
    ("the-real-mccoy-1967", "McCoy Tyner", "jazz"),
    # bridge
    ("idle-moments-1963", "Grant Green", "bridge"),
    ("midnight-blue-1963", "Kenny Burrell", "bridge"),
    # blues
    ("moanin-in-the-moonlight-1959", "Howlin' Wolf", "blues"),
    ("king-of-the-delta-blues-singers-1961", "Robert Johnson", "blues"),
    ("folk-singer-1964", "Muddy Waters", "blues"),
    ("live-at-the-regal-1965", "B.B. King", "blues"),
    ("i-left-my-blues-in-san-francisco-1967", "Buddy Guy", "blues"),
]


def albums_for(api: TestClient, listener_id: str) -> list[dict]:
    response = api.get("/api/albums", headers={"X-Listener-Id": listener_id})
    assert response.status_code == 200
    return response.json()["albums"]


def in_library(albums: list[dict]) -> set[str]:
    return {album["id"] for album in albums if album["in_personal_library"]}


def test_the_catalog_lists_the_twenty_albums_by_family_and_year(api: TestClient) -> None:
    albums = albums_for(api, "ariel")
    assert [(album["id"], album["artist"], album["family"]) for album in albums] == SEED_CATALOG
    assert all(album["id"].endswith(f"-{album['year']}") for album in albums)


def test_an_album_has_exactly_the_fields_of_the_contract(api: TestClient) -> None:
    kind_of_blue = next(album for album in albums_for(api, "ariel") if album["id"] == "kind-of-blue-1959")
    assert kind_of_blue == {
        "id": "kind-of-blue-1959",
        "title": "Kind of Blue",
        "artist": "Miles Davis",
        "year": 1959,
        "label": "Columbia",
        "family": "jazz",
        "styles": ["Jazz modal"],
        "in_personal_library": True,
    }


def test_the_main_style_goes_first(api: TestClient, admin: psycopg.Connection) -> None:
    main_styles = dict(
        admin.execute(
            "SELECT album_id, name FROM album_styles JOIN styles ON styles.id = style_id WHERE is_main"
        ).fetchall()
    )
    albums = albums_for(api, "ariel")
    assert any(len(album["styles"]) > 1 for album in albums)
    assert {album["id"]: album["styles"][0] for album in albums} == main_styles


def test_each_listener_sees_only_their_own_library_in_the_catalog(api: TestClient, admin: psycopg.Connection) -> None:
    admin.execute("INSERT INTO personal_library (listener_id, album_id) VALUES ('lucas', 'giant-steps-1960')")

    assert in_library(albums_for(api, "ariel")) == {"kind-of-blue-1959", "folk-singer-1964"}
    assert in_library(albums_for(api, "lucas")) == {"kind-of-blue-1959", "folk-singer-1964", "giant-steps-1960"}


def album_detail(api: TestClient, listener_id: str, album_id: str) -> dict:
    response = api.get(f"/api/albums/{album_id}", headers={"X-Listener-Id": listener_id})
    assert response.status_code == 200
    return response.json()


def test_the_album_sheet_has_exactly_the_fields_of_the_contract(api: TestClient) -> None:
    assert album_detail(api, "ariel", "folk-singer-1964") == {
        "id": "folk-singer-1964",
        "title": "Folk Singer",
        "artist": "Muddy Waters",
        "year": 1964,
        "label": "Chess",
        "family": "blues",
        "styles": ["Blues del Delta", "Blues de Chicago"],
        "in_personal_library": True,
        "summary": (
            "Muddy Waters deja la guitarra eléctrica y graba su único disco totalmente acústico, pensado por Chess para"
            " el público del folk. Lo acompañan Willie Dixon, Clifton James y un joven Buddy Guy."
        ),
        # Primero quien lidera, después quienes acompañan y al final la producción; dentro de cada rol, por nombre.
        "musicians": [
            {"name": "Muddy Waters", "role": "leader", "instrument": "voz y guitarra"},
            {"name": "Buddy Guy", "role": "sideman", "instrument": "guitarra"},
            {"name": "Clifton James", "role": "sideman", "instrument": "batería"},
            {"name": "Willie Dixon", "role": "sideman", "instrument": "contrabajo"},
            {"name": "Ralph Bass", "role": "producer", "instrument": "producción"},
            {"name": "Willie Dixon", "role": "producer", "instrument": "producción"},
        ],
        "source_url": "https://musicbrainz.org/release-group/7cd640e8-7009-3217-a085-08384da9e49a",
    }


def test_every_album_of_the_catalog_has_a_sheet_that_agrees_with_the_list(api: TestClient) -> None:
    for album in albums_for(api, "ariel"):
        sheet = album_detail(api, "ariel", album["id"])
        assert {field: sheet[field] for field in album} == album
        assert sheet["summary"] and sheet["musicians"]


def test_the_sheet_marks_only_the_library_of_whoever_asks(api: TestClient, admin: psycopg.Connection) -> None:
    admin.execute("DELETE FROM personal_library WHERE listener_id = 'ariel'")

    assert album_detail(api, "ariel", "kind-of-blue-1959")["in_personal_library"] is False
    assert album_detail(api, "lucas", "kind-of-blue-1959")["in_personal_library"] is True


def test_an_album_id_with_a_null_character_is_rejected(api: TestClient) -> None:
    assert api.get("/api/albums/kind%00of", headers={"X-Listener-Id": "ariel"}).status_code == 422


def test_an_album_outside_the_catalog_answers_unknown_album(api: TestClient) -> None:
    response = api.get("/api/albums/bitches-brew-1970", headers={"X-Listener-Id": "ariel"})
    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail.keys() == {"reason", "message", "trace_id"}
    assert detail["reason"] == "unknown_album"
    assert "Catálogo semilla" in detail["message"]
    assert detail["trace_id"] is None


def test_the_sheet_needs_a_known_listener(api: TestClient) -> None:
    response = api.get("/api/albums/kind-of-blue-1959")
    assert response.status_code == 400
    assert response.json()["detail"]["reason"] == "unknown_listener"

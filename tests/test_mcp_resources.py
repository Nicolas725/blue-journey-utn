"""Los MCP Resources de solo lectura: el contexto que el agente recibe de cada álbum y del Oyente."""

import asyncio
import json
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from fastmcp import Client
from fastmcp.exceptions import MCPError


@pytest.fixture
def read(mcp_url: str) -> Any:
    def read(uri: str) -> Any:
        async def ask() -> list:
            async with Client(f"{mcp_url}/mcp") as client:
                return await client.read_resource(uri)

        [content] = asyncio.run(ask())
        assert content.mime_type == "application/json"
        return json.loads(content.text)

    return read


def paths_to(rows: list[dict], album_id: str) -> list[dict]:
    return [row for row in rows if row["album_id"] == album_id]


def test_the_album_resource_is_the_sheet_without_any_listener(read: Any, api: TestClient) -> None:
    sheet = api.get("/api/albums/folk-singer-1964", headers={"X-Listener-Id": "ariel"}).json()
    del sheet["in_personal_library"]

    assert read("bluejourney://album/folk-singer-1964") == sheet


def test_an_unknown_album_has_no_resource(read: Any) -> None:
    with pytest.raises(MCPError, match="thriller-1982"):
        read("bluejourney://album/thriller-1982")


def test_the_library_resource_is_the_same_document_the_api_publishes(
    read: Any, api: TestClient, admin: psycopg.Connection
) -> None:
    admin.execute("INSERT INTO personal_library (listener_id, album_id) VALUES ('lucas', 'giant-steps-1960')")

    lucas = read("bluejourney://library/lucas")
    assert lucas == api.get("/api/library", headers={"X-Listener-Id": "lucas"}).json()
    assert "giant-steps-1960" in lucas["library"]
    assert "giant-steps-1960" not in read("bluejourney://library/ariel")["library"]


def test_a_candidate_has_one_row_per_path_of_one_hop(read: Any) -> None:
    rows = read("bluejourney://album/kind-of-blue-1959/candidates")

    source_url = "https://musicbrainz.org/release-group/77cf47ba-58cd-3f3d-a5f9-79bf89860421"
    assert paths_to(rows, "a-love-supreme-1965") == [
        {
            "album_id": "a-love-supreme-1965",
            "hop": 1,
            "connection_type": "documentary_relation",
            "evidence_path": ["kind-of-blue-1959", "a-love-supreme-1965"],
            "detail": (
                "Coltrane tocó en Kind of Blue y después llevó el enfoque modal todavía más lejos en su carrera como"
                " líder. A Love Supreme es uno de sus discos modales."
            ),
            "source_url": "https://en.wikipedia.org/wiki/Kind_of_Blue",
        },
        {
            "album_id": "a-love-supreme-1965",
            "hop": 1,
            "connection_type": "shared_musician",
            "evidence_path": ["kind-of-blue-1959", "john-coltrane", "a-love-supreme-1965"],
            "detail": "John Coltrane: saxo tenor en Kind of Blue; voz y saxo tenor en A Love Supreme",
            "source_url": source_url,
        },
        {
            "album_id": "a-love-supreme-1965",
            "hop": 1,
            "connection_type": "same_style",
            "evidence_path": ["kind-of-blue-1959", "jazz-modal", "a-love-supreme-1965"],
            "detail": "Jazz modal",
            "source_url": source_url,
        },
    ]


def test_albums_on_the_same_label_are_connected(read: Any) -> None:
    rows = read("bluejourney://album/kind-of-blue-1959/candidates")

    # Dos géneros y ningún músico en común: solo los une el sello.
    [row] = paths_to(rows, "king-of-the-delta-blues-singers-1961")
    assert (row["hop"], row["connection_type"], row["detail"]) == (1, "same_label", "Columbia")
    assert row["evidence_path"] == ["kind-of-blue-1959", "Columbia", "king-of-the-delta-blues-singers-1961"]


def test_a_documentary_relation_is_followed_from_either_end(read: Any) -> None:
    [from_target] = [
        row
        for row in read("bluejourney://album/kind-of-blue-1959/candidates")
        if row["connection_type"] == "documentary_relation" and row["album_id"] == "milestones-1958"
    ]
    # El Catálogo la guarda al revés, de Milestones a Kind of Blue: el camino igual sale del álbum pedido.
    assert from_target["evidence_path"] == ["kind-of-blue-1959", "milestones-1958"]
    assert "primera composición modal" in from_target["detail"]


def test_two_hops_go_through_a_bridge_musician(read: Any) -> None:
    rows = read("bluejourney://album/kind-of-blue-1959/candidates")

    bridges = [row for row in paths_to(rows, "the-real-mccoy-1967") if row["hop"] == 2]
    assert [row["evidence_path"] for row in bridges] == [
        ["kind-of-blue-1959", "john-coltrane", "a-love-supreme-1965", "elvin-jones", "the-real-mccoy-1967"],
        ["kind-of-blue-1959", "john-coltrane", "a-love-supreme-1965", "mccoy-tyner", "the-real-mccoy-1967"],
    ]
    assert {row["connection_type"] for row in bridges} == {"bridge_musician"}
    assert bridges[1]["detail"] == (
        "John Coltrane tocó en Kind of Blue y en A Love Supreme; McCoy Tyner, en A Love Supreme y en The Real McCoy"
    )


def test_a_producer_in_common_is_not_a_musical_connection(read: Any, admin: psycopg.Connection) -> None:
    [shared] = admin.execute(
        "SELECT count(*) FROM album_musicians WHERE musician_id = 'alfred-lion' AND role = 'producer'"
    ).fetchone()
    assert shared > 1

    for album_id in ["moanin-1958", "somethin-else-1958", "maiden-voyage-1965"]:
        rows = read(f"bluejourney://album/{album_id}/candidates")
        assert rows
        assert not any("alfred-lion" in row["evidence_path"] for row in rows)


def test_the_candidates_do_not_know_the_listener_and_are_not_cut(read: Any, admin: psycopg.Connection) -> None:
    rows = read("bluejourney://album/milestones-1958/candidates")

    # Ya está en las 4 Bibliotecas personales, y hay más álbumes que los 8 que recibe el modelo.
    assert paths_to(rows, "kind-of-blue-1959")
    assert len({row["album_id"] for row in rows}) > 8
    assert "milestones-1958" not in {row["album_id"] for row in rows}
    assert [row["hop"] for row in rows] == sorted(row["hop"] for row in rows)

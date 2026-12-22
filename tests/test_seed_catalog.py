"""El Catálogo semilla que queda en la base: las conexiones de las que dependen las Recomendaciones."""

import re
import subprocess
import sys

import psycopg
import pytest

SEEDED_TABLES = [
    "albums",
    "musicians",
    "album_musicians",
    "styles",
    "album_styles",
    "album_relations",
    "listeners",
    "personal_library",
]
INSTRUMENTS = {
    "armónica",
    "bajo",
    "bajo eléctrico",
    "batería",
    "celesta",
    "clarinete",
    "congas",
    "contrabajo",
    "guitarra",
    "guitarra eléctrica",
    "piano",
    "producción",
    "saxo alto",
    "saxo tenor",
    "trombón",
    "trompeta",
    "vibráfono",
    "voz",
    "órgano",
}


def snapshot(admin: psycopg.Connection) -> dict[str, list]:
    return {table: admin.execute(f"SELECT * FROM {table} ORDER BY 1, 2, 3").fetchall() for table in SEEDED_TABLES}


def test_running_the_seed_again_restores_the_same_catalog(admin: psycopg.Connection) -> None:
    before = snapshot(admin)
    admin.execute(
        """
        UPDATE albums SET title = 'Otro' WHERE id = 'kind-of-blue-1959';
        UPDATE album_styles SET is_main = false;
        DELETE FROM album_relations;
        INSERT INTO musicians (id, name) VALUES ('intruso', 'Intruso');
        INSERT INTO album_musicians VALUES ('kind-of-blue-1959', 'intruso', 'sideman', 'piano', NULL);
        """
    )

    subprocess.run([sys.executable, "-m", "app.seed"], check=True)

    assert snapshot(admin) == before


def test_running_the_seed_again_only_gives_the_initial_library_to_a_new_listener(admin: psycopg.Connection) -> None:
    admin.execute("DELETE FROM personal_library WHERE listener_id IN ('ariel', 'lucas')")
    admin.execute("DELETE FROM listeners WHERE id = 'lucas'")

    subprocess.run([sys.executable, "-m", "app.seed"], check=True)

    libraries = "SELECT album_id FROM personal_library WHERE listener_id = %s ORDER BY album_id"
    assert admin.execute(libraries, ["ariel"]).fetchall() == []
    assert admin.execute(libraries, ["lucas"]).fetchall() == [("folk-singer-1964",), ("kind-of-blue-1959",)]


def test_the_seed_never_undoes_what_a_listener_approved(admin: psycopg.Connection) -> None:
    admin.execute(
        """
        INSERT INTO proposals (id, listener_id, operation_type, status, proposed_payload, current_value,
            proposed_value, json_patch, human_summary, trace_id, skill, skill_version, selected_ids)
        VALUES ('HITL-8F3A19C2', 'ariel', 'add_to_library', 'COMMITTED', '[]', '[]', '[]', '[]', 'S',
            gen_random_uuid(), 'add_to_library', '1.0.0', '{giant-steps-1960}');
        INSERT INTO personal_library (listener_id, album_id, proposal_id)
        VALUES ('ariel', 'giant-steps-1960', 'HITL-8F3A19C2');
        """
    )
    before = snapshot(admin)

    subprocess.run([sys.executable, "-m", "app.seed"], check=True)

    assert snapshot(admin) == before


def test_the_four_listeners_start_with_the_same_two_albums(admin: psycopg.Connection) -> None:
    rows = admin.execute("SELECT listener_id, album_id, proposal_id FROM personal_library").fetchall()
    assert sorted(rows) == [
        (listener_id, album_id, None)
        for listener_id in ("ariel", "juan-manuel", "lucas", "nicolas")
        for album_id in ("folk-singer-1964", "kind-of-blue-1959")
    ]


def test_every_album_has_one_main_style_a_leader_tracks_and_a_musicbrainz_source(admin: psycopg.Connection) -> None:
    incomplete = admin.execute(
        """
        SELECT id FROM albums
        WHERE (SELECT count(*) FROM album_styles WHERE album_id = albums.id AND is_main) <> 1
           OR NOT EXISTS (SELECT FROM album_musicians WHERE album_id = albums.id AND role = 'leader')
           OR jsonb_array_length(tracks) = 0
           OR source_url <> 'https://musicbrainz.org/release-group/' || mbid
           OR documentary_summary = ''
        """
    ).fetchall()
    assert incomplete == []


def test_every_musician_is_identified_in_musicbrainz_and_plays_in_some_album(admin: psycopg.Connection) -> None:
    orphans = admin.execute(
        "SELECT id FROM musicians WHERE mbid IS NULL OR id NOT IN (SELECT musician_id FROM album_musicians)"
    ).fetchall()
    assert orphans == []


def test_the_instruments_are_in_spanish(admin: psycopg.Connection) -> None:
    names = {name for (name,) in admin.execute("SELECT instrument FROM album_musicians")}
    names |= {name for (name,) in admin.execute("SELECT main_instrument FROM musicians WHERE main_instrument <> ''")}
    # Quien toca más de uno los lleva en el mismo crédito: «saxo alto, saxo tenor y clarinete».
    assert {instrument for name in names for instrument in re.split(", | y ", name)} == INSTRUMENTS


def test_session_dates_keep_the_precision_of_the_source(admin: psycopg.Connection) -> None:
    dates = {
        date
        for (date,) in admin.execute(
            "SELECT session_date FROM album_musicians WHERE album_id = 'folk-singer-1964' AND role <> 'producer'"
        )
    }
    assert dates == {"1963-09"}


def test_every_relation_explains_itself_and_cites_a_source(admin: psycopg.Connection) -> None:
    relations = admin.execute(
        "SELECT source_album_id, target_album_id, documentary_explanation, source_url FROM album_relations"
    ).fetchall()
    assert relations
    for source, target, explanation, source_url in relations:
        assert source != target
        assert len(explanation) > 20
        assert source_url.startswith("https://")


@pytest.mark.parametrize(
    ("album", "musician", "next_album"),
    [
        ("kind-of-blue-1959", "john-coltrane", "a-love-supreme-1965"),
        ("a-love-supreme-1965", "mccoy-tyner", "the-real-mccoy-1967"),
    ],
)
def test_kind_of_blue_reaches_the_real_mccoy_in_two_hops(
    admin: psycopg.Connection, album: str, musician: str, next_album: str
) -> None:
    albums = admin.execute("SELECT album_id FROM album_musicians WHERE musician_id = %s", [musician]).fetchall()
    assert {(album,), (next_album,)} <= set(albums)

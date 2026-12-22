"""Seed idempotente: `docker compose exec api uv run python -m app.seed`."""

import os
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from app.contracts.listeners import INITIAL_LIBRARY, ListenerProfile
from app.contracts.seed_catalog import SeedCatalog

SEED_CATALOG_FILE = Path(__file__).parent.parent / "db" / "seed" / "seed_catalog.json"

LISTENERS = [
    ListenerProfile(id="ariel", display_name="Ariel", level="beginner"),
    ListenerProfile(id="juan-manuel", display_name="Juan Manuel", level="intermediate"),
    ListenerProfile(id="lucas", display_name="Lucas", level="beginner"),
    ListenerProfile(id="nicolas", display_name="Nicolás", level="intermediate"),
]


def seed(database_url: str) -> SeedCatalog:
    """Carga los datos iniciales en una sola transacción. Repetirlo no cambia ninguna Biblioteca personal."""
    catalog = SeedCatalog.model_validate_json(SEED_CATALOG_FILE.read_text(encoding="utf-8"))
    with psycopg.connect(database_url) as connection:
        load_catalog(connection.cursor(), catalog)
        load_listeners(connection.cursor())
    return catalog


def load_catalog(cursor: psycopg.Cursor, catalog: SeedCatalog) -> None:
    """Deja el Catálogo semilla igual al JSON.

    Los álbumes se actualizan en su lugar, porque las Bibliotecas personales los referencian.
    Lo demás se reemplaza entero, así no queda nada que el JSON ya no tenga.
    """
    cursor.executemany(
        """
        INSERT INTO albums (id, title, year, label, studio_or_session, documentary_summary, tracks, mbid, source_url)
        VALUES (%(id)s, %(title)s, %(year)s, %(label)s, %(studio_or_session)s, %(documentary_summary)s, %(tracks)s,
            %(mbid)s, %(source_url)s)
        ON CONFLICT (id) DO UPDATE SET
            title = EXCLUDED.title,
            year = EXCLUDED.year,
            label = EXCLUDED.label,
            studio_or_session = EXCLUDED.studio_or_session,
            documentary_summary = EXCLUDED.documentary_summary,
            tracks = EXCLUDED.tracks,
            mbid = EXCLUDED.mbid,
            source_url = EXCLUDED.source_url
        """,
        [
            {**album.model_dump(exclude={"styles", "musicians"}), "tracks": Jsonb(album.tracks)}
            for album in catalog.albums
        ],
    )

    # RESTART IDENTITY: las relaciones reciben siempre los mismos ids.
    cursor.execute("TRUNCATE album_relations, album_styles, album_musicians, styles, musicians RESTART IDENTITY")
    cursor.executemany(
        "INSERT INTO styles (id, name, family, description) VALUES (%(id)s, %(name)s, %(family)s, %(description)s)",
        [style.model_dump() for style in catalog.styles],
    )
    cursor.executemany(
        """
        INSERT INTO musicians (id, name, main_instrument, country, mbid)
        VALUES (%(id)s, %(name)s, %(main_instrument)s, %(country)s, %(mbid)s)
        """,
        [musician.model_dump() for musician in catalog.musicians],
    )
    cursor.executemany(
        "INSERT INTO album_styles (album_id, style_id, is_main) VALUES (%s, %s, %s)",
        [
            (album.id, style_id, position == 0)
            for album in catalog.albums
            for position, style_id in enumerate(album.styles)
        ],
    )
    cursor.executemany(
        """
        INSERT INTO album_musicians (album_id, musician_id, role, instrument, session_date)
        VALUES (%(album_id)s, %(musician_id)s, %(role)s, %(instrument)s, %(session_date)s)
        """,
        [{"album_id": album.id, **credit.model_dump()} for album in catalog.albums for credit in album.musicians],
    )
    cursor.executemany(
        """
        INSERT INTO album_relations (source_album_id, target_album_id, type, documentary_explanation, source_url)
        VALUES (%(source_album_id)s, %(target_album_id)s, %(type)s, %(documentary_explanation)s, %(source_url)s)
        """,
        [relation.model_dump() for relation in catalog.relations],
    )


def load_listeners(cursor: psycopg.Cursor) -> None:
    """Los Oyentes, y la Biblioteca inicial solo de los que crea esta corrida.

    La de un Oyente que ya estaba no se toca: solo cambia con una Propuesta aprobada, también si quitó un disco inicial.
    """
    existing = {listener_id for (listener_id,) in cursor.execute("SELECT id FROM listeners")}
    cursor.executemany(
        """
        INSERT INTO listeners (id, display_name, level)
        VALUES (%(id)s, %(display_name)s, %(level)s)
        ON CONFLICT (id) DO UPDATE SET display_name = EXCLUDED.display_name, level = EXCLUDED.level
        """,
        [listener.model_dump() for listener in LISTENERS],
    )
    cursor.executemany(
        "INSERT INTO personal_library (listener_id, album_id) VALUES (%s, %s)",
        [
            (listener.id, album_id)
            for listener in LISTENERS
            if listener.id not in existing
            for album_id in INITIAL_LIBRARY
        ],
    )


if __name__ == "__main__":
    loaded = seed(os.environ["DATABASE_URL_ADMIN"])
    print(f"Seed listo: {len(loaded.albums)} álbumes y {len(LISTENERS)} Oyentes.")

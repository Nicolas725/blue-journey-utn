"""Seed idempotente: `docker compose exec api uv run python -m app.seed`."""

import os

import psycopg

from app.contracts.listeners import SeedListener

LISTENERS = [
    SeedListener(id="ariel", display_name="Ariel", level="beginner"),
    SeedListener(id="juan-manuel", display_name="Juan Manuel", level="intermediate"),
    SeedListener(id="lucas", display_name="Lucas", level="beginner"),
    SeedListener(id="nicolas", display_name="Nicolás", level="intermediate"),
]


def seed(database_url: str) -> None:
    """Carga los datos iniciales en una sola transacción. Correrlo de nuevo deja el mismo estado."""
    with psycopg.connect(database_url) as connection:
        connection.cursor().executemany(
            """
            INSERT INTO listeners (id, display_name, level)
            VALUES (%(id)s, %(display_name)s, %(level)s)
            ON CONFLICT (id) DO UPDATE SET display_name = EXCLUDED.display_name, level = EXCLUDED.level
            """,
            [listener.model_dump() for listener in LISTENERS],
        )


if __name__ == "__main__":
    seed(os.environ["DATABASE_URL_ADMIN"])
    print(f"Seed listo: {len(LISTENERS)} Oyentes.")

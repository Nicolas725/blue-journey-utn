"""El Selector de Oyente: quiénes son los Oyentes y cómo los entrega la API."""

import subprocess
import sys

import psycopg
from fastapi.testclient import TestClient


def test_the_api_lists_the_four_listeners_without_a_header(api: TestClient) -> None:
    response = api.get("/api/listeners")
    assert response.status_code == 200
    assert response.json() == {
        "listeners": [
            {"id": "ariel", "display_name": "Ariel"},
            {"id": "juan-manuel", "display_name": "Juan Manuel"},
            {"id": "lucas", "display_name": "Lucas"},
            {"id": "nicolas", "display_name": "Nicolás"},
        ]
    }


def test_running_the_seed_again_restores_the_same_listeners(admin: psycopg.Connection) -> None:
    before = admin.execute("SELECT * FROM listeners ORDER BY id").fetchall()
    admin.execute("UPDATE listeners SET display_name = 'Otro', level = 'intermediate' WHERE id = 'ariel'")

    subprocess.run([sys.executable, "-m", "app.seed"], check=True)

    assert admin.execute("SELECT * FROM listeners ORDER BY id").fetchall() == before
    assert admin.execute("SELECT id, level FROM listeners ORDER BY id").fetchall() == [
        ("ariel", "beginner"),
        ("juan-manuel", "intermediate"),
        ("lucas", "beginner"),
        ("nicolas", "intermediate"),
    ]


def test_the_api_reports_that_it_is_ready(api: TestClient) -> None:
    response = api.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

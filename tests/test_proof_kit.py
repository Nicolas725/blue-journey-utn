"""Lo que comparten las 4 pruebas: qué se oculta, cuándo una corrida está `APROBADA` y qué cuenta como fila modificada.

Lo demás de `scripts/proof_kit` lo ejercita cada prueba, en vivo.
"""

import os
import signal
from threading import Timer

import pytest

from proof_kit.output import HIDDEN, Output
from proof_kit.report import Report
from proof_kit.snapshot import changed_rows
from proof_kit.stack import Stack

# Las claves de mentira se arman por partes: así ningún buscador de credenciales las confunde con una real.
GROQ_KEY = "gsk_" + "a1B2" * 12


# ---------- Una sola salida, sin claves ----------


@pytest.mark.parametrize(
    "secret",
    [GROQ_KEY, "sk-or-" + "v1-0a1b2c", "hf_" + "AbCdEf123", "Bearer " + "cualquier.token-1"],
)
def test_no_known_kind_of_key_reaches_the_console_or_a_file(secret, tmp_path, capsys):
    output = Output()
    report = tmp_path / "pruebas" / "PRUEBA.md"

    output.say(f"Falló con {secret}, probá de nuevo")
    output.save(report, f'{{"key": "{secret}"}}\n')

    assert capsys.readouterr().out == f"Falló con {HIDDEN}, probá de nuevo\n"
    assert report.read_text(encoding="utf-8") == f'{{"key": "{HIDDEN}"}}\n'


def test_the_configured_keys_are_hidden_whatever_they_look_like(tmp_path):
    output = Output()
    output.hide_values_of({"OTRO_API_KEY": "clave-sin-prefijo", "HF_TOKEN": "", "USE_KEYRING": "1", "API_PORT": "8000"})
    report = tmp_path / "PRUEBA.md"

    output.save(report, "clave-sin-prefijo en 1 puerto, el 8000")

    assert report.read_text(encoding="utf-8") == f"{HIDDEN} en 1 puerto, el 8000"


def test_a_password_inside_a_url_is_hidden(tmp_path):
    report = tmp_path / "PRUEBA.md"

    Output().save(report, "postgresql://bj_mcp:secreta@db:5432/blue_journey")

    assert report.read_text(encoding="utf-8") == f"postgresql://bj_mcp:{HIDDEN}@db:5432/blue_journey"


# ---------- El veredicto ----------


def finished_report(*results: bool) -> Report:
    report = Report("PRUEBA", script="proof.py")
    for passed in results:
        report.add_check("algo que se verifica", passed)
    report.finished = True
    return report


def test_it_passes_when_it_finished_and_every_check_passed():
    report = finished_report(True, True)

    assert report.verdict == "APROBADA"
    assert "**APROBADA**" in report.render()
    assert "FALLIDA" not in report.render()


def test_one_failed_check_fails_the_proof_and_says_which_one():
    report = finished_report(True)
    report.add_check("La base queda intacta", False, "Se modificaron 2 filas.")

    assert report.verdict == "FALLIDA"
    assert "**FALLIDA**" in report.render()
    assert "APROBADA" not in report.render()
    assert "❌ La base queda intacta. Se modificaron 2 filas." in report.render()


def test_a_proof_that_verified_nothing_does_not_pass():
    assert finished_report().verdict == "FALLIDA"


def test_a_proof_that_was_cut_short_does_not_pass():
    report = Report("PRUEBA", script="proof.py")
    report.add_check("algo que se verifica", True)

    assert report.verdict == "FALLIDA"


def test_an_error_after_the_last_check_fails_the_proof():
    report = finished_report(True)
    report.add_error("No se pudo restaurar el MCP")

    assert report.verdict == "FALLIDA"
    assert "No se pudo restaurar el MCP" in report.render()


# ---------- Filas modificadas ----------

BEFORE = [
    {"row_version": "10", "id": "HITL-00000001", "status": "AWAITING_HUMAN_APPROVAL"},
    {"row_version": "11", "id": "HITL-00000002", "status": "COMMITTED"},
]


def test_the_same_rows_in_another_order_are_not_a_change():
    assert changed_rows("proposals", BEFORE, BEFORE[::-1]) == 0


def test_each_row_updated_added_or_deleted_counts_once():
    updated = {**BEFORE[0], "row_version": "12", "status": "COMMITTED"}
    added = {"row_version": "13", "id": "HITL-00000003", "status": "AWAITING_HUMAN_APPROVAL"}

    assert changed_rows("proposals", BEFORE, [updated, BEFORE[1]]) == 1
    assert changed_rows("proposals", BEFORE, [*BEFORE, added]) == 1
    assert changed_rows("proposals", BEFORE, [BEFORE[0]]) == 1


def test_writing_the_same_values_again_is_a_change():
    rewritten = {**BEFORE[0], "row_version": "12"}

    assert changed_rows("proposals", BEFORE, [rewritten, BEFORE[1]]) == 1


def test_rows_of_two_listeners_with_the_same_album_are_different_rows():
    row = {"row_version": "1", "album_id": "kind-of-blue-1959"}
    ariel, nicolas = {**row, "listener_id": "ariel"}, {**row, "listener_id": "nicolas"}

    assert changed_rows("personal_library", [ariel, nicolas], [ariel]) == 1


# ---------- Interrupciones ----------


@pytest.fixture
def slow_docker(tmp_path, monkeypatch):
    """Un `docker` que tarda. Devuelve el archivo que crea al terminar."""
    finished = tmp_path / "finished"
    docker = tmp_path / "docker"
    docker.write_text(f"#!/bin/sh\nsleep 0.6\ntouch {finished}\n")
    docker.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    return finished


def test_ctrl_c_waits_for_docker_compose_to_finish(slow_docker):
    """Cortado por la mitad, `docker compose up` deja un contenedor que después no se puede restaurar."""
    Timer(0.2, os.kill, (os.getpid(), signal.SIGINT)).start()

    with pytest.raises(KeyboardInterrupt):
        Stack().compose("up")

    assert slow_docker.exists()


def test_an_ignored_ctrl_c_stays_ignored_while_restoring(slow_docker):
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        Timer(0.2, os.kill, (os.getpid(), signal.SIGINT)).start()
        Stack().compose("up")
    finally:
        signal.signal(signal.SIGINT, previous)

    assert slow_docker.exists()

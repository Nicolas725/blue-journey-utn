"""`run_all_proofs.py`: las pruebas en orden, hasta la primera que falla (docs/contratos/webapp-y-pruebas.md §13)."""

from pathlib import Path

import pytest

from run_all_proofs import PROOFS, run_all


@pytest.fixture
def proofs(tmp_path):
    """Escribe pruebas de mentira que salen con esos códigos. Cada una anota que corrió, con el nombre que ve."""

    def write(*exit_codes: int) -> list[Path]:
        scripts = []
        for number, code in enumerate(exit_codes, start=1):
            script = tmp_path / f"proof_{number}.py"
            script.write_text(
                "import sys\n"
                "from pathlib import Path\n"
                "script = Path(sys.argv[0])\n"
                "with script.with_name('ran.txt').open('a') as ran:\n"
                "    ran.write(f'{script.name} ')\n"
                "if __name__ == '__main__':\n"
                f"    sys.exit({code})\n"
            )
            scripts.append(script)
        return scripts

    return write


@pytest.fixture
def evidence(tmp_path):
    folder = tmp_path / "pruebas"
    folder.mkdir()
    return folder


def ran(tmp_path: Path) -> list[str]:
    return (tmp_path / "ran.txt").read_text().split()


def test_it_runs_every_proof_in_order_and_succeeds_if_all_of_them_passed(proofs, evidence, tmp_path, capsys):
    assert run_all(proofs(0, 0, 0, 0), evidence) == 0

    assert ran(tmp_path) == ["proof_1.py", "proof_2.py", "proof_3.py", "proof_4.py"]
    summary = capsys.readouterr().out
    assert summary.count("APROBADA") == 4
    assert "FALLIDA" not in summary


def test_it_stops_at_the_first_proof_that_failed(proofs, evidence, tmp_path, capsys):
    assert run_all(proofs(0, 1, 0, 0), evidence) != 0

    assert ran(tmp_path) == ["proof_1.py", "proof_2.py"]
    summary = capsys.readouterr().out
    assert "APROBADA   proof_1.py" in summary
    assert "FALLIDA    proof_2.py" in summary
    assert "no corrió  proof_3.py" in summary
    assert "no corrió  proof_4.py" in summary


def test_the_evidence_of_an_earlier_run_does_not_stay_next_to_the_new_one(proofs, evidence):
    for name in ("PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md", "audit_trace.jsonl", "notas.txt"):
        (evidence / name).write_text("de otra corrida")

    run_all(proofs(1), evidence)

    assert [path.name for path in evidence.iterdir()] == ["notas.txt"]


def test_it_covers_the_four_proofs_of_the_contract():
    assert [path.name for path in PROOFS] == sorted(path.name for path in PROOFS[0].parent.glob("proof_*.py"))
    assert len(PROOFS) == 4

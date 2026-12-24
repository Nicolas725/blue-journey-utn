"""Corre las 4 pruebas del Filtro Gandalf, una detrás de la otra, y corta si una falla.

uv run python scripts/run_all_proofs.py   (docs/contratos/webapp-y-pruebas.md §13)
"""

import runpy
import sys
from collections.abc import Sequence
from pathlib import Path

from export_audit_trace import AUDIT_TRACE
from proof_kit import EVIDENCE_DIR, use_utf8_console

# La 4 va última: exporta la auditoría de toda la corrida y busca claves en los 4 reportes.
PROOFS = [
    Path(__file__).with_name(name)
    for name in (
        "proof_1_zero_blind_buttons.py",
        "proof_2_contextual_skills.py",
        "proof_3_hitl_diff_patch.py",
        "proof_4_traceability_fallback.py",
    )
]


def run_all(proofs: Sequence[Path] = PROOFS, evidence: Path = EVIDENCE_DIR) -> int:
    """Devuelve `0` solo si las aprobó a todas."""
    use_utf8_console()
    # Si esta corrida se corta, no puede quedar mezclada con los reportes de otra.
    for old in (*evidence.glob("PRUEBA_*.md"), evidence / AUDIT_TRACE.name):
        old.unlink(missing_ok=True)

    results: list[str] = []
    for proof in proofs:
        results.append("APROBADA" if run(proof) == 0 else "FALLIDA")
        if results[-1] == "FALLIDA":
            break
        print(flush=True)

    print("\nResumen")
    for proof, result in zip(proofs, [*results, *["no corrió"] * (len(proofs) - len(results))], strict=True):
        print(f"  {result:<10} {proof.name}")
    return 0 if results == ["APROBADA"] * len(proofs) else 1


def run(proof: Path) -> int | str | None:
    """Igual que `python <script>`, en este mismo proceso.

    Así Ctrl+C le llega a la prueba, que restaura los servicios.
    """
    try:
        runpy.run_path(str(proof), run_name="__main__")
    except SystemExit as finished:
        return finished.code
    return 0


if __name__ == "__main__":
    sys.exit(run_all())

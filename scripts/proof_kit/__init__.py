"""Lo que comparten las 4 pruebas del Filtro Gandalf (docs/contratos/webapp-y-pruebas.md §13).

Cada script define sus pasos sobre un `Proof` y termina con `run_proof(...)`.
"""

from proof_kit.output import EVIDENCE_DIR, Output, markdown_table, use_utf8_console
from proof_kit.proof import LISTENER, Proof, run_proof
from proof_kit.stack import ROOT, Stack, StackError

__all__ = [
    "EVIDENCE_DIR",
    "LISTENER",
    "ROOT",
    "Output",
    "Proof",
    "Stack",
    "StackError",
    "markdown_table",
    "run_proof",
    "use_utf8_console",
]

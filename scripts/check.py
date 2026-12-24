"""Comando único de verificación local (modo rápido por defecto, `--full` con ambas suites).

Uso:
  uv run python scripts/check.py
  uv run python scripts/check.py --full
"""

import argparse
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Step:
    name: str
    command: list[str]
    cwd: Path


def steps_for(
    *,
    full: bool = False,
    platform: str = sys.platform,
    python_executable: str = sys.executable,
    root: Path = REPO_ROOT,
) -> list[Step]:
    """Devuelve los pasos en orden de ejecución para el modo pedido."""
    npm = "npm.cmd" if platform == "win32" else "npm"
    frontend = root / "frontend"
    steps = [
        Step(
            name="ruff",
            command=[
                "docker",
                "compose",
                "run",
                "--rm",
                "--no-deps",
                "tests",
                "ruff",
                "check",
                "app",
                "scripts",
                "tests",
            ],
            cwd=root,
        ),
        Step(
            name="mypy",
            command=["docker", "compose", "run", "--rm", "--no-deps", "tests", "mypy", "app", "scripts"],
            cwd=root,
        ),
        Step(name="biome", command=[npm, "run", "lint"], cwd=frontend),
        Step(name="env-vars", command=[python_executable, str(root / "scripts" / "check_env_vars.py")], cwd=root),
    ]
    if full:
        steps.extend(
            [
                Step(name="backend-tests", command=["docker", "compose", "run", "--rm", "--build", "tests"], cwd=root),
                Step(name="frontend-tests", command=[npm, "test"], cwd=frontend),
            ]
        )
    return steps


def run_step(step: Step) -> int:
    print(f"\n==> [{step.name}] {' '.join(step.command)}", flush=True)
    try:
        completed = subprocess.run(step.command, cwd=step.cwd, check=False)
    except OSError as error:
        print(f"Error al ejecutar {step.name}: {error}", file=sys.stderr)
        return 1
    return completed.returncode


def run_checks(steps: Sequence[Step], runner: Callable[[Step], int] = run_step) -> int:
    """Ejecuta todos los pasos, imprime el resumen y devuelve `1` si alguno falló."""
    failed: list[str] = []
    for step in steps:
        code = runner(step)
        status = "OK" if code == 0 else f"FALLO (exit {code})"
        print(f"[{step.name}] {status}", flush=True)
        if code != 0:
            failed.append(step.name)

    if failed:
        print(f"\nVerificación FALLIDA. Pasos con error: {', '.join(failed)}", file=sys.stderr)
        return 1
    print(f"\nVerificación OK ({len(steps)} pasos).")
    return 0


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecuta los controles de verificación local (rápido por defecto, --full agrega las suites)."
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Además de los controles rápidos, ejecuta las suites de backend y frontend.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, runner: Callable[[Step], int] = run_step) -> int:
    args = _parse_args(argv)
    return run_checks(steps_for(full=args.full), runner=runner)


if __name__ == "__main__":
    sys.exit(main())

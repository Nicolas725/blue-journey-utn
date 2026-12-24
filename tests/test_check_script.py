"""Tests de frontera de entrada para `scripts/check.py`."""

from collections.abc import Callable
from pathlib import Path

import pytest

from check import REPO_ROOT, Step, main, run_step, steps_for

RUFF_CMD = [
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
]
MYPY_CMD = ["docker", "compose", "run", "--rm", "--no-deps", "tests", "mypy", "app", "scripts"]
BACKEND_TESTS_CMD = ["docker", "compose", "run", "--rm", "--build", "tests"]


def test_fast_mode_lists_ruff_mypy_biome_and_env_vars_in_order() -> None:
    steps = steps_for(full=False, platform="linux", python_executable="/usr/bin/python3", root=Path("/repo"))

    assert steps == [
        Step(name="ruff", command=RUFF_CMD, cwd=Path("/repo")),
        Step(name="mypy", command=MYPY_CMD, cwd=Path("/repo")),
        Step(name="biome", command=["npm", "run", "lint"], cwd=Path("/repo/frontend")),
        Step(
            name="env-vars",
            command=["/usr/bin/python3", str(Path("/repo/scripts/check_env_vars.py"))],
            cwd=Path("/repo"),
        ),
    ]
    assert REPO_ROOT.is_dir()


def test_full_mode_appends_backend_and_frontend_suites_in_order() -> None:
    steps = steps_for(full=True, platform="linux", python_executable="/usr/bin/python3", root=Path("/repo"))

    assert [step.name for step in steps] == [
        "ruff",
        "mypy",
        "biome",
        "env-vars",
        "backend-tests",
        "frontend-tests",
    ]
    assert steps[0].command == RUFF_CMD
    assert steps[1].command == MYPY_CMD
    assert steps[4] == Step(name="backend-tests", command=BACKEND_TESTS_CMD, cwd=Path("/repo"))
    assert steps[5] == Step(name="frontend-tests", command=["npm", "test"], cwd=Path("/repo/frontend"))


def test_windows_uses_npm_cmd_for_biome_and_frontend_tests() -> None:
    steps = steps_for(full=True, platform="win32", python_executable="python.exe", root=Path("/repo"))
    by_name = {step.name: step for step in steps}

    assert by_name["biome"].command == ["npm.cmd", "run", "lint"]
    assert by_name["frontend-tests"].command == ["npm.cmd", "test"]


def test_main_succeeds_when_all_steps_pass_in_fast_and_full_modes() -> None:
    seen_fast: list[str] = []
    seen_full: list[str] = []

    def record(target: list[str]) -> Callable[[Step], int]:
        def runner(step: Step) -> int:
            target.append(step.name)
            return 0

        return runner

    assert main([], runner=record(seen_fast)) == 0
    assert seen_fast == ["ruff", "mypy", "biome", "env-vars"]

    assert main(["--full"], runner=record(seen_full)) == 0
    assert seen_full == ["ruff", "mypy", "biome", "env-vars", "backend-tests", "frontend-tests"]


@pytest.mark.parametrize(
    "failing_step",
    ["ruff", "mypy", "biome", "env-vars", "backend-tests", "frontend-tests"],
)
def test_main_propagates_failure_when_any_step_fails(failing_step: str, capsys: pytest.CaptureFixture[str]) -> None:
    def runner(step: Step) -> int:
        return 2 if step.name == failing_step else 0

    exit_code = main(["--full"], runner=runner)

    assert exit_code != 0
    captured = capsys.readouterr()
    assert failing_step in captured.err


def test_run_step_returns_nonzero_when_executable_is_missing(capsys: pytest.CaptureFixture[str]) -> None:
    step = Step(name="missing", command=["comando-inexistente-bj-test"], cwd=REPO_ROOT)

    assert run_step(step) != 0
    assert "missing" in capsys.readouterr().err

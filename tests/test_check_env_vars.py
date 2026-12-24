"""Tests de frontera de CLI para `scripts/check_env_vars.py`."""

import subprocess
import sys
from pathlib import Path

from check_env_vars import EXCEPTIONS

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check_env_vars.py"


def run_check(*extra_args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *extra_args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_passes_when_every_compose_variable_is_declared_or_excepted(tmp_path: Path) -> None:
    compose = tmp_path / "docker-compose.yml"
    env_example = tmp_path / ".env.example"
    compose.write_text(
        "services:\n"
        "  api:\n"
        "    image: ${COMPOSE_PROJECT_NAME}-backend\n"
        "    environment:\n"
        "      API_PORT: ${API_PORT:-8000}\n"
        "      EXPORTED_VAR: ${EXPORTED_VAR:-ok}\n"
        "      GROQ_BASE_URL: ${GROQ_BASE_URL:-}\n",
        encoding="utf-8",
    )
    env_example.write_text("API_PORT=\nexport EXPORTED_VAR=valor\n", encoding="utf-8")

    result = run_check("--compose", str(compose), "--env-example", str(env_example))

    assert result.returncode == 0, result.stderr + result.stdout


def test_fails_and_names_undeclared_variable_not_in_exceptions(tmp_path: Path) -> None:
    compose = tmp_path / "docker-compose.yml"
    env_example = tmp_path / ".env.example"
    compose.write_text(
        "services:\n"
        "  api:\n"
        "    environment:\n"
        "      API_PORT: ${API_PORT:-8000}\n"
        "      EXTRA: ${VAR_SIN_DECLARAR:-valor}\n"
        "      OTRA: ${OTRA_SIN_DECLARAR}\n",
        encoding="utf-8",
    )
    env_example.write_text("API_PORT=\n", encoding="utf-8")

    result = run_check("--compose", str(compose), "--env-example", str(env_example))

    assert result.returncode != 0
    output = result.stderr + result.stdout
    assert "VAR_SIN_DECLARAR" in output
    assert "OTRA_SIN_DECLARAR" in output


def test_ignores_commented_variables_and_escaped_dollars(tmp_path: Path) -> None:
    compose = tmp_path / "docker-compose.yml"
    env_example = tmp_path / ".env.example"
    compose.write_text(
        "# ${IGNORED_FULL_LINE:-x}\n"
        "services:\n"
        "  api:\n"
        "    environment:\n"
        "      API_PORT: ${API_PORT:-8000} # ${IGNORED_INLINE:-x}\n"
        "      LITERAL: '$${IGNORED_ESCAPED}'\n"
        "      HASH_IN_URL: \"http://example.com/${DECLARED_PATH:-a}#${IGNORED_NOT_COMMENT}\"\n",
        encoding="utf-8",
    )
    env_example.write_text("# IGNORED_ENV=1\nAPI_PORT=\nDECLARED_PATH=\nIGNORED_NOT_COMMENT=\n", encoding="utf-8")

    result = run_check("--compose", str(compose), "--env-example", str(env_example))

    assert result.returncode == 0, result.stderr + result.stdout


def test_fails_cleanly_when_compose_file_is_missing(tmp_path: Path) -> None:
    missing = tmp_path / "no-existe.yml"
    env_example = tmp_path / ".env.example"
    env_example.write_text("API_PORT=\n", encoding="utf-8")

    result = run_check("--compose", str(missing), "--env-example", str(env_example))

    assert result.returncode != 0
    assert "no-existe.yml" in result.stderr + result.stdout
    assert "Traceback" not in result.stderr


def test_fails_cleanly_when_env_example_file_is_missing(tmp_path: Path) -> None:
    compose = tmp_path / "docker-compose.yml"
    compose.write_text("services: {}\n", encoding="utf-8")
    missing = tmp_path / ".env.no-existe"

    result = run_check("--compose", str(compose), "--env-example", str(missing))

    assert result.returncode != 0
    assert ".env.no-existe" in result.stderr + result.stdout
    assert "Traceback" not in result.stderr


def test_real_repository_files_pass() -> None:
    result = run_check()

    assert result.returncode == 0, result.stderr + result.stdout


def test_env_example_declares_mcp_enabled_with_its_default_value() -> None:
    env_example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")

    assert "MCP_ENABLED=true" in env_example.splitlines()


def test_only_the_documented_exceptions_remain_and_each_has_a_reason() -> None:
    assert set(EXCEPTIONS) == {"COMPOSE_PROJECT_NAME", "GROQ_BASE_URL", "OPENROUTER_BASE_URL", "HF_BASE_URL"}
    for name, reason in EXCEPTIONS.items():
        assert isinstance(reason, str) and reason.strip(), f"{name} no tiene motivo documentado"

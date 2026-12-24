"""Tests de frontera CLI para `scripts/worktree_env.py` sobre repositorios y worktrees reales."""

import json
import os
import re
import socket
import stat
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "worktree_env.py"
DEFAULT_PORTS = {8000, 8001, 5432, 5173}
PORT_KEYS = ("API_PORT", "MCP_PORT", "DB_PORT", "WEB_PORT")
COMPOSE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def _git(cwd: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return result.stdout.strip()


def _init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", "main")
    _git(path, "config", "user.email", "test@example.com")
    _git(path, "config", "user.name", "Test")
    (path / "README.md").write_text("hola\n", encoding="utf-8")
    _git(path, "add", "README.md")
    _git(path, "commit", "-m", "initial")
    return path


def _add_worktree(repo: Path, path: Path, branch: str) -> Path:
    _git(repo, "worktree", "add", "-b", branch, str(path))
    return path


def _parse_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#"):
            continue
        key, value = line.split("=", 1)
        values[key] = value
    return values


def _run_cli(cwd: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _make_docker_stub(tmp_path: Path, exit_code: int = 0) -> tuple[dict[str, str], Path]:
    bin_dir = tmp_path / "stub-bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    log_file = tmp_path / "docker-calls.jsonl"
    stub_py = bin_dir / "docker_stub.py"
    stub_py.write_text(
        "\n".join(
            [
                "import json, sys",
                "from pathlib import Path",
                f"log = Path({str(log_file)!r})",
                "with log.open('a', encoding='utf-8') as f:",
                "    f.write(json.dumps(sys.argv[1:]) + '\\n')",
                f"raise SystemExit({exit_code})",
            ]
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    if os.name == "nt":
        shim = bin_dir / "docker.cmd"
        shim.write_text(
            f'@echo off\r\n"{sys.executable}" "{stub_py}" %*\r\nexit /b %ERRORLEVEL%\r\n',
            encoding="utf-8",
        )
    else:
        shim = bin_dir / "docker"
        shim.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{stub_py}" "$@"\n',
            encoding="utf-8",
            newline="\n",
        )
        shim.chmod(shim.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    env = os.environ.copy()
    env["PATH"] = str(bin_dir) + os.pathsep + env.get("PATH", "")
    return env, log_file


def _read_docker_calls(log_file: Path) -> list[list[str]]:
    if not log_file.exists():
        return []
    return [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.mark.parametrize("subcommand", ["up", "down"])
def test_refuses_to_run_in_main_checkout(tmp_path: Path, subcommand: str) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    result = _run_cli(repo, subcommand)
    assert result.returncode != 0
    assert "checkout principal" in result.stderr.lower()
    assert not (repo / ".env").exists()


def test_up_creates_distinct_projects_and_ports_for_two_worktrees(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt_a = _add_worktree(repo, tmp_path / "WT Alpha", "branch-a")
    wt_b = _add_worktree(repo, tmp_path / "wt-beta", "branch-b")

    res_a = _run_cli(wt_a, "up")
    res_b = _run_cli(wt_b, "up")

    assert res_a.returncode == 0, res_a.stderr
    assert res_b.returncode == 0, res_b.stderr

    raw_a = (wt_a / ".env").read_bytes()
    raw_b = (wt_b / ".env").read_bytes()
    assert b"\r" not in raw_a
    assert b"\r" not in raw_b

    env_a = _parse_env(wt_a / ".env")
    env_b = _parse_env(wt_b / ".env")

    assert env_a["COMPOSE_PROJECT_NAME"] != env_b["COMPOSE_PROJECT_NAME"]
    for env in (env_a, env_b):
        assert COMPOSE_NAME_RE.match(env["COMPOSE_PROJECT_NAME"])
        assert env["COMPOSE_PROJECT_NAME"] != "blue-journey"
        assert env["WATCHFILES_FORCE_POLLING"] == "true"

    ports_a = {int(env_a[key]) for key in PORT_KEYS}
    ports_b = {int(env_b[key]) for key in PORT_KEYS}
    assert len(ports_a) == 4
    assert len(ports_b) == 4
    assert ports_a.isdisjoint(DEFAULT_PORTS)
    assert ports_b.isdisjoint(DEFAULT_PORTS)
    assert ports_a.isdisjoint(ports_b)
    assert env_a["COMPOSE_PROJECT_NAME"] in res_a.stdout


def test_up_refuses_to_overwrite_existing_env(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-existing", "branch-existing")
    env_path = wt / ".env"
    original = "COMPOSE_PROJECT_NAME=custom-proj\n"
    env_path.write_text(original, encoding="utf-8", newline="\n")

    result = _run_cli(wt, "up")

    assert result.returncode != 0
    assert ".env" in result.stderr
    assert env_path.read_text(encoding="utf-8") == original


def test_up_skips_port_already_bound_on_loopback(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-bound", "branch-bound")

    first = _run_cli(wt, "up")
    assert first.returncode == 0, first.stderr
    busy_port = int(_parse_env(wt / ".env")["API_PORT"])
    (wt / ".env").unlink()

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", busy_port))
        sock.listen(1)
        second = _run_cli(wt, "up")

    assert second.returncode == 0, second.stderr
    assigned = {int(_parse_env(wt / ".env")[key]) for key in PORT_KEYS}
    assert busy_port not in assigned


def test_up_skips_ports_declared_in_other_worktree_env(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt_a = _add_worktree(repo, tmp_path / "wt-target", "branch-target")
    wt_b = _add_worktree(repo, tmp_path / "wt-other", "branch-other")

    first = _run_cli(wt_a, "up")
    assert first.returncode == 0, first.stderr
    taken_env = (wt_a / ".env").read_text(encoding="utf-8")
    taken_ports = {int(_parse_env(wt_a / ".env")[key]) for key in PORT_KEYS}
    (wt_a / ".env").unlink()
    (wt_b / ".env").write_text(taken_env, encoding="utf-8", newline="\n")

    second = _run_cli(wt_a, "up")
    assert second.returncode == 0, second.stderr
    assigned = {int(_parse_env(wt_a / ".env")[key]) for key in PORT_KEYS}
    assert assigned.isdisjoint(taken_ports)


def test_up_without_copy_keys_does_not_copy_llm_keys(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-no-keys", "branch-no-keys")
    groq = "gsk_" + "NoCopy1234" * 2
    openrouter = "sk-or-v1-" + "NoCopy5678" * 2
    hf = "hf_" + "NoCopy9012" * 2
    (repo / ".env").write_text(
        f"GROQ_API_KEY={groq}\nOPENROUTER_API_KEY={openrouter}\nHF_TOKEN={hf}\nBJ_ADMIN_PASSWORD=admin-secret\n",
        encoding="utf-8",
        newline="\n",
    )

    result = _run_cli(wt, "up")

    assert result.returncode == 0, result.stderr
    env = _parse_env(wt / ".env")
    for key in ("GROQ_API_KEY", "OPENROUTER_API_KEY", "HF_TOKEN", "BJ_ADMIN_PASSWORD"):
        assert key not in env
    combined = result.stdout + result.stderr
    for sentinel in (groq, openrouter, hf, "admin-secret"):
        assert sentinel not in combined


def test_up_copy_keys_copies_only_non_empty_llm_keys_silently(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-keys", "branch-keys")
    groq = "gsk_" + "SentinelA1" * 2
    openrouter = "sk-or-v1-" + "SentinelB2" * 2
    admin_pw = "admin-" + "SentinelC3" * 2
    other_secret = "other-" + "SentinelD4" * 2
    (repo / ".env").write_text(
        "\n".join(
            [
                f"GROQ_API_KEY={groq}",
                f'OPENROUTER_API_KEY="{openrouter}"',
                "HF_TOKEN=",
                f"BJ_ADMIN_PASSWORD={admin_pw}",
                f"OTHER_SECRET={other_secret}",
                "API_PORT=9999",
            ]
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

    result = _run_cli(wt, "up", "--copy-keys")

    assert result.returncode == 0, result.stderr
    env = _parse_env(wt / ".env")
    assert env["GROQ_API_KEY"] == groq
    assert env["OPENROUTER_API_KEY"] == openrouter
    assert "HF_TOKEN" not in env
    assert "BJ_ADMIN_PASSWORD" not in env
    assert "OTHER_SECRET" not in env
    assert env["API_PORT"] != "9999"

    for sentinel in (groq, openrouter, admin_pw, other_secret):
        assert sentinel not in result.stdout
        assert sentinel not in result.stderr


def test_up_copy_keys_fails_when_main_env_is_missing(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-missing-main-env", "branch-missing-main-env")

    result = _run_cli(wt, "up", "--copy-keys")

    assert result.returncode != 0
    assert ".env" in result.stderr
    assert not (wt / ".env").exists()


def test_up_copy_keys_fails_cleanly_on_invalid_utf8_without_leaking_secret(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-invalid-utf8", "branch-invalid-utf8")
    groq = "gsk_" + "Utf8Sentinel" * 2
    (repo / ".env").write_bytes(f"GROQ_API_KEY={groq}\n".encode() + b"BAD=\xff\xfe\n")

    result = _run_cli(wt, "up", "--copy-keys")

    assert result.returncode != 0
    assert "Traceback" not in result.stderr
    assert ".env" in result.stderr
    assert groq not in result.stdout
    assert groq not in result.stderr
    assert not (wt / ".env").exists()


def test_up_copy_keys_from_subdirectory_copies_hf_token_to_root(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-subdir", "branch-subdir")
    subdir = wt / "nested" / "dir"
    subdir.mkdir(parents=True)
    hf = "hf_" + "SentinelH5" * 2
    (repo / ".env").write_text(f"HF_TOKEN={hf}\n", encoding="utf-8", newline="\n")

    result = _run_cli(subdir, "up", "--copy-keys")

    assert result.returncode == 0, result.stderr
    assert not (subdir / ".env").exists()
    assert _parse_env(wt / ".env")["HF_TOKEN"] == hf
    assert hf not in result.stdout
    assert hf not in result.stderr


def test_down_tears_down_only_its_own_project_and_deletes_env(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt_a = _add_worktree(repo, tmp_path / "wt-down-a", "branch-down-a")
    wt_b = _add_worktree(repo, tmp_path / "wt-down-b", "branch-down-b")

    assert _run_cli(wt_a, "up").returncode == 0
    assert _run_cli(wt_b, "up").returncode == 0
    project_a = _parse_env(wt_a / ".env")["COMPOSE_PROJECT_NAME"]
    env_b_before = (wt_b / ".env").read_text(encoding="utf-8")

    env, log_file = _make_docker_stub(tmp_path, exit_code=0)
    result = _run_cli(wt_a, "down", env=env)

    assert result.returncode == 0, result.stderr
    assert _read_docker_calls(log_file) == [["compose", "-p", project_a, "down", "-v", "--remove-orphans"]]
    assert not (wt_a / ".env").exists()
    assert (wt_b / ".env").read_text(encoding="utf-8") == env_b_before


def test_down_keeps_env_when_docker_compose_fails(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-fail", "branch-fail")

    assert _run_cli(wt, "up").returncode == 0
    env_before = (wt / ".env").read_text(encoding="utf-8")
    env, log_file = _make_docker_stub(tmp_path, exit_code=1)

    result = _run_cli(wt, "down", env=env)

    assert result.returncode != 0
    assert len(_read_docker_calls(log_file)) == 1
    assert (wt / ".env").read_text(encoding="utf-8") == env_before


@pytest.mark.parametrize(
    "env_content",
    [
        pytest.param(None, id="missing-env"),
        pytest.param("API_PORT=19000\n", id="missing-project-name"),
        pytest.param("COMPOSE_PROJECT_NAME=\n", id="empty-project-name"),
        pytest.param("COMPOSE_PROJECT_NAME=blue-journey\n", id="default-project-name"),
    ],
)
def test_down_refuses_invalid_or_default_project_without_calling_docker(
    tmp_path: Path, env_content: str | None
) -> None:
    repo = _init_repo(tmp_path / "main-repo")
    wt = _add_worktree(repo, tmp_path / "wt-invalid", "branch-invalid")
    if env_content is not None:
        (wt / ".env").write_text(env_content, encoding="utf-8", newline="\n")

    env, log_file = _make_docker_stub(tmp_path, exit_code=0)
    result = _run_cli(wt, "down", env=env)

    assert result.returncode != 0
    assert _read_docker_calls(log_file) == []
    if env_content is not None:
        assert (wt / ".env").read_text(encoding="utf-8") == env_content

"""CLI multiplataforma para armar y desarmar el entorno aislado (`.env` y stack Compose) de un worktree."""

import argparse
import hashlib
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PROJECT_NAME = "blue-journey"
COMPOSE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
PORT_KEYS = ("API_PORT", "MCP_PORT", "DB_PORT", "WEB_PORT")
LLM_KEY_NAMES = ("GROQ_API_KEY", "OPENROUTER_API_KEY", "HF_TOKEN")
DEFAULT_PORTS = frozenset({8000, 8001, 5432, 5173})
PORT_RANGE_START = 18000
PORT_RANGE_END = 30000
ENV_LINE_RE = re.compile(
    r"""^\s*(?:export\s+)?(?P<name>[A-Za-z_]\w*)\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)'|(?P<plain>.*?))(?:\s+#.*)?\s*$"""
)


class WorktreeEnvError(Exception):
    """Error esperado al operar el entorno aislado de un worktree."""


@dataclass(frozen=True)
class WorktreeInfo:
    root: Path
    git_dir: Path
    common_dir: Path

    @property
    def is_main_checkout(self) -> bool:
        return self.git_dir == self.common_dir


def _git(cwd: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except FileNotFoundError:
        raise WorktreeEnvError("No se encontró `git` en el PATH.") from None
    if result.returncode != 0:
        detail = result.stderr.strip() or f"código {result.returncode}"
        raise WorktreeEnvError(f"Falló `git {' '.join(args)}`: {detail}")
    return result.stdout.strip()


def _resolve_git_path(cwd: Path, raw: str) -> Path:
    path = Path(raw)
    return (cwd / path).resolve() if not path.is_absolute() else path.resolve()


def _inspect_worktree(cwd: Path) -> WorktreeInfo:
    root = _resolve_git_path(cwd, _git(cwd, "rev-parse", "--show-toplevel"))
    git_dir = _resolve_git_path(cwd, _git(cwd, "rev-parse", "--git-dir"))
    common_dir = _resolve_git_path(cwd, _git(cwd, "rev-parse", "--git-common-dir"))
    return WorktreeInfo(root=root, git_dir=git_dir, common_dir=common_dir)


def _require_linked_worktree(cwd: Path) -> WorktreeInfo:
    info = _inspect_worktree(cwd)
    if info.is_main_checkout:
        raise WorktreeEnvError(
            "Este comando no se puede ejecutar en el checkout principal; usalo solo dentro de un worktree vinculado."
        )
    return info


def _parse_env(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in text.removeprefix("\ufeff").splitlines():
        match = ENV_LINE_RE.match(raw_line)
        if not match:
            continue
        value = match.group("double")
        if value is None:
            value = match.group("single")
        if value is None:
            value = match.group("plain") or ""
        values[match.group("name")] = value
    return values


def _build_project_name(worktree_root: Path) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", worktree_root.name.lower())
    slug = re.sub(r"-{2,}", "-", slug).strip("-_")[:24] or "wt"
    digest = hashlib.sha256(str(worktree_root).encode("utf-8")).hexdigest()[:8]
    return f"bj-wt-{slug}-{digest}"


def _list_worktrees(cwd: Path) -> list[Path]:
    output = _git(cwd, "worktree", "list", "--porcelain")
    paths: list[Path] = []
    for line in output.splitlines():
        if line.startswith("worktree "):
            paths.append(Path(line.removeprefix("worktree ")).resolve())
    return paths


def _reserved_ports(worktrees: list[Path], current: Path) -> set[int]:
    reserved = set(DEFAULT_PORTS)
    for wt in worktrees:
        if wt == current:
            continue
        env_path = wt / ".env"
        if not env_path.is_file():
            continue
        try:
            values = _parse_env(env_path.read_text(encoding="utf-8"))
        except OSError:
            continue
        for key in PORT_KEYS:
            raw = values.get(key, "").strip()
            if raw.isdigit():
                reserved.add(int(raw))
    return reserved


def _is_port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def _pick_ports(reserved: set[int], seed: str) -> dict[str, int]:
    span = PORT_RANGE_END - PORT_RANGE_START
    offset = int.from_bytes(hashlib.sha256(seed.encode("utf-8")).digest()[:4], "big") % span
    chosen: list[int] = []
    used = set(reserved)
    for step in range(span):
        candidate = PORT_RANGE_START + ((offset + step) % span)
        if candidate in used:
            continue
        if not _is_port_free(candidate):
            continue
        chosen.append(candidate)
        used.add(candidate)
        if len(chosen) == len(PORT_KEYS):
            return dict(zip(PORT_KEYS, chosen, strict=True))
    raise WorktreeEnvError("No se encontraron 4 puertos libres para aislar este worktree.")


def _read_main_llm_keys(common_dir: Path) -> dict[str, str]:
    main_env = common_dir.parent / ".env"
    if not main_env.is_file():
        raise WorktreeEnvError(f"No se encontró {main_env} para copiar las claves LLM.")
    try:
        values = _parse_env(main_env.read_text(encoding="utf-8"))
    except UnicodeDecodeError:
        raise WorktreeEnvError(f"No se pudo leer {main_env}: codificación UTF-8 inválida.") from None
    except OSError as exc:
        raise WorktreeEnvError(f"No se pudo leer {main_env}: {exc.strerror or type(exc).__name__}") from None
    return {name: values[name] for name in LLM_KEY_NAMES if values.get(name, "").strip()}


def _cmd_up(info: WorktreeInfo, *, copy_keys: bool) -> None:
    env_path = info.root / ".env"
    if env_path.exists():
        raise WorktreeEnvError(
            f"Ya existe {env_path}; no se sobrescribe. Corré `down` primero si querés regenerarlo."
        )
    copied_keys = _read_main_llm_keys(info.common_dir) if copy_keys else {}
    project_name = _build_project_name(info.root)
    other_ports = _reserved_ports(_list_worktrees(info.root), info.root)
    ports = _pick_ports(other_ports, seed=project_name)

    lines = [
        f"COMPOSE_PROJECT_NAME={project_name}",
        *(f"{key}={ports[key]}" for key in PORT_KEYS),
        "WATCHFILES_FORCE_POLLING=true",
        *(f"{name}={value}" for name, value in copied_keys.items()),
    ]
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    port_summary = ", ".join(f"{key}={ports[key]}" for key in PORT_KEYS)
    print(f"Entorno listo: {project_name} ({port_summary})")
    if copy_keys:
        if copied_keys:
            print(f"Claves copiadas (sin mostrar valores): {', '.join(copied_keys)}")
        else:
            print("No había claves LLM con valor para copiar en el `.env` principal.")


def _cmd_down(info: WorktreeInfo) -> None:
    env_path = info.root / ".env"
    if not env_path.is_file():
        raise WorktreeEnvError(f"No se encontró {env_path}; nada para desarmar en este worktree.")
    try:
        values = _parse_env(env_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise WorktreeEnvError(f"No se pudo leer {env_path}: {exc.strerror or type(exc).__name__}") from None

    project_name = values.get("COMPOSE_PROJECT_NAME", "").strip()
    if not project_name:
        raise WorktreeEnvError(f"Falta `COMPOSE_PROJECT_NAME` en {env_path}.")
    if project_name.lower() == DEFAULT_PROJECT_NAME:
        raise WorktreeEnvError(
            f"Se rechaza desarmar el proyecto por defecto `{DEFAULT_PROJECT_NAME}` desde esta CLI."
        )
    if not COMPOSE_NAME_RE.match(project_name):
        raise WorktreeEnvError(f"`COMPOSE_PROJECT_NAME` inválido en {env_path}: {project_name!r}.")

    docker_bin = shutil.which("docker")
    if docker_bin is None:
        raise WorktreeEnvError("No se encontró `docker` en el PATH.")

    result = subprocess.run(
        [docker_bin, "compose", "-p", project_name, "down", "-v", "--remove-orphans"],
        cwd=info.root,
    )
    if result.returncode != 0:
        raise WorktreeEnvError(
            f"`docker compose -p {project_name} down` falló (código {result.returncode}); se conserva {env_path}."
        )

    env_path.unlink()
    print(f"Entorno eliminado: {project_name} (contenedores, volúmenes y `.env`).")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Arma o desarma el entorno aislado de un worktree.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    up_parser = subparsers.add_parser("up", help="Genera el archivo `.env` aislado para este worktree.")
    up_parser.add_argument(
        "--copy-keys",
        action="store_true",
        help="Copia en silencio las claves LLM desde el `.env` del checkout principal.",
    )
    subparsers.add_parser("down", help="Baja contenedores y volúmenes de este worktree y borra su `.env`.")
    args = parser.parse_args(argv)

    try:
        info = _require_linked_worktree(Path.cwd())
        if args.command == "up":
            _cmd_up(info, copy_keys=args.copy_keys)
        else:
            _cmd_down(info)
        return 0
    except WorktreeEnvError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Verifica que toda variable referenciada en `docker-compose.yml` esté en `.env.example` o exceptuada.

Uso: `uv run python scripts/check_env_vars.py [--compose RUTA] [--env-example RUTA]`
"""

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_COMPOSE = REPO_ROOT / "docker-compose.yml"
DEFAULT_ENV_EXAMPLE = REPO_ROOT / ".env.example"

# Variables presentes en docker-compose.yml que no se declaran en .env.example, con su motivo.
EXCEPTIONS: dict[str, str] = {
    "MCP_ENABLED": (
        "Excepción temporal por D-20 (#60): se omite de .env.example mientras se decide si documentarla; "
        "retirar esta entrada si #60 la incorpora."
    ),
    "COMPOSE_PROJECT_NAME": (
        "Variable reservada de Docker Compose para aislar el nombre del proyecto (por ejemplo, en worktrees); "
        "el valor por defecto vive en `name:` de docker-compose.yml."
    ),
    "GROQ_BASE_URL": (
        "Override opcional para pruebas y stubs locales del proveedor Groq; en uso normal se usa el endpoint "
        "por defecto definido en app/agent/providers.py."
    ),
    "OPENROUTER_BASE_URL": (
        "Override opcional para pruebas y stubs locales del proveedor OpenRouter; en uso normal se usa el endpoint "
        "por defecto definido en app/agent/providers.py."
    ),
    "HF_BASE_URL": (
        "Override opcional para pruebas y stubs locales del proveedor Hugging Face; en uso normal se usa el endpoint "
        "por defecto definido en app/agent/providers.py."
    ),
}

_COMPOSE_VAR_RE = re.compile(r"(\$\$)|\$\{([A-Za-z_][A-Za-z0-9_]*)(?:[^}]*)\}")
_ENV_KEY_RE = re.compile(r"^[ \t]*(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*=")


def _strip_yaml_comment(line: str) -> str:
    quote: str | None = None
    index = 0
    while index < len(line):
        char = line[index]
        if quote is not None:
            if quote == '"' and char == "\\":
                index += 2
                continue
            if char == quote:
                quote = None
        elif char in ("'", '"'):
            quote = char
        elif char == "#" and (index == 0 or line[index - 1].isspace()):
            return line[:index]
        index += 1
    return line


def extract_compose_vars(text: str) -> set[str]:
    """Devuelve los nombres de variables `${VAR...}` en texto YAML, ignorando comentarios y escapes `$$`."""
    found: set[str] = set()
    for raw_line in text.splitlines():
        line = _strip_yaml_comment(raw_line)
        for match in _COMPOSE_VAR_RE.finditer(line):
            var_name = match.group(2)
            if var_name is not None:
                found.add(var_name)
    return found


def extract_env_keys(text: str) -> set[str]:
    """Devuelve las claves declaradas en un archivo `.env.example`."""
    keys: set[str] = set()
    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _ENV_KEY_RE.match(raw_line)
        if match is not None:
            keys.add(match.group(1))
    return keys


def find_undeclared_vars(compose_text: str, env_example_text: str) -> list[str]:
    """Lista ordenada de variables de Compose ausentes tanto en `.env.example` como en `EXCEPTIONS`."""
    referenced = extract_compose_vars(compose_text)
    declared = extract_env_keys(env_example_text)
    allowed = declared | EXCEPTIONS.keys()
    return sorted(referenced - allowed)


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compara las variables de docker-compose.yml contra .env.example y las excepciones documentadas."
    )
    parser.add_argument("--compose", type=Path, default=DEFAULT_COMPOSE, help="Ruta a docker-compose.yml.")
    parser.add_argument("--env-example", type=Path, default=DEFAULT_ENV_EXAMPLE, help="Ruta a .env.example.")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    missing_files = [path for path in (args.compose, args.env_example) if not path.is_file()]
    if missing_files:
        for path in missing_files:
            print(f"Error: no existe el archivo {path}", file=sys.stderr)
        return 1

    compose_text = args.compose.read_text(encoding="utf-8")
    env_example_text = args.env_example.read_text(encoding="utf-8")
    undeclared = find_undeclared_vars(compose_text, env_example_text)
    if undeclared:
        print(
            "Variables en Compose que no están en .env.example ni en EXCEPTIONS:",
            file=sys.stderr,
        )
        for name in undeclared:
            print(f"  - {name}", file=sys.stderr)
        return 1

    print("OK: todas las variables de Compose están declaradas en .env.example o en EXCEPTIONS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

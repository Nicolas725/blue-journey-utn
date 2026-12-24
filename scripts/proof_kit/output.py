"""Única salida de los scripts, a la consola y a los archivos. Todo pasa por `redact`."""

import io
import json
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from proof_kit.anti_leak import KEY_SHAPES, own_env, secret_values

EVIDENCE_DIR = Path(__file__).parents[2] / "docs" / "pruebas"

HIDDEN = "[OCULTO]"

# Además de lo que tiene forma de clave: ante la duda, se oculta.
KEY_PREFIXES = re.compile(r"(?:gsk_|sk-or-|hf_)[\w.-]*|Bearer\s+[\w.~+/=-]*")
# Las contraseñas de la base solo viajan en una URL. No se buscan por su valor: por defecto son el nombre del rol.
URL_PASSWORD = re.compile(r"(://[^\s:/@]+:)[^\s/@]+(?=@)")


class Output:
    def __init__(self) -> None:
        self._secrets: list[str] = []

    def hide_values_of(self, environment: Mapping[str, str]) -> None:
        """Oculta también las claves configuradas y las de `.env`, tengan la forma que tengan."""
        # Son otras que las de `environment` si la terminal define la misma variable.
        self._secrets = [*secret_values(environment), *secret_values(own_env())]

    def redact(self, text: str) -> str:
        for secret in self._secrets:
            text = text.replace(secret, HIDDEN)
        for shape in (*KEY_SHAPES.values(), KEY_PREFIXES):
            text = shape.sub(HIDDEN, text)
        return URL_PASSWORD.sub(rf"\1{HIDDEN}", text)

    def say(self, text: str = "") -> None:
        print(self.redact(text), flush=True)

    def save(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.redact(text), encoding="utf-8", newline="\n")


def use_utf8_console() -> None:
    """La consola de Windows no siempre escribe en UTF-8, y menos si se redirige a un archivo."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")


def as_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def markdown_table(rows: Sequence[Mapping[str, Any]]) -> str:
    """Las filas de una consulta, como las lee una persona. Las columnas salen de la primera fila."""
    if not rows:
        return "(0 filas)"
    lines = [list(rows[0]), ["---"] * len(rows[0]), *(map(as_cell, row.values()) for row in rows)]
    return "\n".join(f"| {' | '.join(line)} |" for line in lines)


def as_cell(value: Any) -> str:
    if value is None:
        return "NULL"
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return text.replace("|", "\\|").replace("\n", " ")

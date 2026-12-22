"""Única salida de los scripts, a la consola y a los archivos. Todo pasa por `redact`."""

import json
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

EVIDENCE_DIR = Path(__file__).parents[2] / "docs" / "pruebas"

HIDDEN = "[OCULTO]"

SECRET_VARIABLE = re.compile(r"KEY|TOKEN|SECRET", re.IGNORECASE)
# Más amplio que lo que busca la auditoría anti-leak de la Prueba 4: ante la duda, se oculta.
KNOWN_KEYS = re.compile(r"(?:gsk_|sk-or-|hf_)[\w.-]*|Bearer\s+[\w.~+/=-]*")
# Las contraseñas de la base solo viajan en una URL. No se buscan por su valor: por defecto son el nombre del rol.
URL_PASSWORD = re.compile(r"(://[^\s:/@]+:)[^\s/@]+(?=@)")


class Output:
    def __init__(self) -> None:
        self._secrets: list[str] = []

    def hide_values_of(self, environment: Mapping[str, str]) -> None:
        """Oculta también las claves configuradas, tengan la forma que tengan."""
        self._secrets = secret_values(environment)

    def redact(self, text: str) -> str:
        for secret in self._secrets:
            text = text.replace(secret, HIDDEN)
        return URL_PASSWORD.sub(rf"\1{HIDDEN}", KNOWN_KEYS.sub(HIDDEN, text))

    def say(self, text: str = "") -> None:
        print(self.redact(text), flush=True)

    def save(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.redact(text), encoding="utf-8", newline="\n")


def secret_values(environment: Mapping[str, str]) -> list[str]:
    """Las claves que hay entre unas variables. Primero las más largas, por si una contiene a otra."""
    # Un valor corto no es una clave, y ocultarlo rompería el reporte (`USE_KEYRING=1` taparía cada `1`).
    values = {value for name, value in environment.items() if len(value) >= 8 and SECRET_VARIABLE.search(name)}
    return sorted(values, key=len, reverse=True)


def use_utf8_console() -> None:
    """La consola de Windows no siempre escribe en UTF-8, y menos si se redirige a un archivo."""
    for stream in (sys.stdout, sys.stderr):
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

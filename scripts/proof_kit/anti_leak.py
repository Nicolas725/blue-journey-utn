"""La auditoría anti-leak de la Prueba 4. Dice dónde hay una clave expuesta, nunca cuál es."""

import re
import subprocess
from collections.abc import Iterable, Sequence
from pathlib import Path

from proof_kit.stack import ROOT, StackError

# Solo tokens con forma de clave: nombrar un prefijo en un texto no es una fuga. `Output` oculta más que esto.
KEY_SHAPES = {
    "una clave de Groq": re.compile(r"gsk_[\w-]{16,}"),
    "una clave de OpenRouter": re.compile(r"sk-or-v\d+-[\w-]{16,}"),
    "una clave de Hugging Face": re.compile(r"hf_[\w-]{16,}"),
    # Con algún número: así no se confunde con una frase como «Bearer authentication».
    "un token `Bearer`": re.compile(r"(?i:bearer)\s+(?=[\w.~+/=-]*\d)[\w.~+/=-]{16,}"),
}
CREDENTIAL_VARIABLE = re.compile(r"(?:KEY|TOKEN|SECRET|PASSWORD)$", re.IGNORECASE)
FILE_MEANT_FOR_KEYS = re.compile(
    r"(?:^|/)(?:\.env|\.env\.(?!example$)[^/]*|Credenciales/.*|[^/]*api[-_]?key[^/]*|[^/]*\.pem)$", re.IGNORECASE
)
ENV_LINE = re.compile(
    r"""^\s*(?:export\s+)?(?P<name>\w+)\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)'|(?P<plain>.*?))(?:\s+#.*)?\s*$"""
)


def exposed_keys(paths: Iterable[Path], *, secrets: Sequence[str], root: Path = ROOT) -> list[str]:
    """Dónde aparece algo con forma de clave o el valor de una de `secrets`: `archivo:línea (qué parece)`."""
    found = []
    for path in paths:
        # Sin los bytes nulos, un archivo UTF-16 (lo que escribe `>` en PowerShell) se lee igual que uno UTF-8.
        text = path.read_bytes().replace(b"\0", b"").decode("utf-8", errors="replace")
        for number, line in enumerate(text.split("\n"), start=1):
            kinds = [kind for kind, shape in KEY_SHAPES.items() if shape.search(line)]
            if any(secret in line for secret in secrets):
                kinds.append("el valor de una clave configurada")
            if kinds:
                found.append(f"{path.relative_to(root).as_posix()}:{number} ({', '.join(kinds)})")
    return found


def files_meant_for_keys(paths: Iterable[str]) -> list[str]:
    """Los que por su nombre guardan claves, como `.env` o lo que haya en `Credenciales/`."""
    return [path for path in paths if FILE_MEANT_FOR_KEYS.search(path)]


def filled_credentials(env_text: str) -> list[str]:
    """Las variables de un `.env` que son una credencial y tienen un valor."""
    return [name for name, value in read_env(env_text).items() if value and CREDENTIAL_VARIABLE.search(name)]


def read_env(text: str) -> dict[str, str]:
    lines = map(ENV_LINE.match, text.removeprefix("\ufeff").splitlines())
    return {line["name"]: line["double"] or line["single"] or line["plain"] or "" for line in lines if line}


# ---------- Git ----------


def versionable_files() -> list[str]:
    """Lo que ya está versionado y lo que `git add` agregaría: todo lo que puede terminar en el repositorio."""
    return listed_paths(git("ls-files", "-z", "--cached", "--others", "--exclude-standard"))


def versioned_files(*paths: str) -> list[str]:
    return listed_paths(git("ls-files", "-z", "--", *paths))


def listed_paths(output: str) -> list[str]:
    return output.split("\0")[:-1]


def ignored_by_gitignore(path: str) -> bool:
    """Lo excluye el `.gitignore` del proyecto, no la configuración de Git de esta computadora."""
    # `archivo:línea:patrón<tab>path`, o nada si ninguna regla lo nombra. Una regla con `!` lo vuelve a incluir.
    rule = git("check-ignore", "--verbose", "--no-index", path, accepted=(0, 1))
    return re.match(r"\.gitignore:\d+:(?!!)", rule) is not None


def git(*arguments: str, accepted: tuple[int, ...] = (0,)) -> str:
    try:
        result = subprocess.run(["git", *arguments], cwd=ROOT, capture_output=True, encoding="utf-8")
    except FileNotFoundError:
        raise StackError("No se encontró `git`, que hace falta para la auditoría anti-leak.") from None
    if result.returncode not in accepted:
        raise StackError(f"Falló `git {arguments[0]}`: {result.stderr.strip()}")
    return result.stdout

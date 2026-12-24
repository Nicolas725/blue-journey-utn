"""La auditoría anti-leak de la Prueba 4: qué cuenta como una clave expuesta y cómo se informa.

Ver docs/contratos/webapp-y-pruebas.md §13.
"""

from pathlib import Path

import pytest

from proof_kit.anti_leak import exposed_keys, files_meant_for_keys, filled_credentials, read_env

# Las claves de mentira se arman por partes: así ni esta auditoría ni un buscador de credenciales las confunden.
GROQ_KEY = "gsk_" + "a1B2" * 13
CONFIGURED_KEY = "clave-propia-sin-prefijo"


def write(folder: Path, name: str, text: str, encoding: str = "utf-8") -> Path:
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode(encoding))
    return path


@pytest.mark.parametrize(
    "key",
    [
        GROQ_KEY,
        "sk-or-" + "v1-" + "0a1b2c3d" * 8,
        "hf_" + "AbCdEfGhIjKlMnOpQr" + "StUvWxYzAbCdEfGh",  # Las de Hugging Face pueden no tener números.
        "Bearer " + "eyJhbGciOiJIUzI1NiJ9" + ".eyJzdWIiOiIxIn0",
        "authorization: bearer " + "0a1b2c3d" * 4,
    ],
)
def test_a_planted_key_is_located_without_repeating_it(key, tmp_path):
    evidence = write(tmp_path, "docs/pruebas/PRUEBA_X.md", f"# Prueba\n\nRespondió con {key}, raro.\n")

    [found] = exposed_keys([evidence], secrets=[], root=tmp_path)

    assert found.startswith("docs/pruebas/PRUEBA_X.md:3 ")
    assert key not in found
    assert key.split()[-1][8:20] not in found


def test_a_configured_key_is_located_whatever_it_looks_like(tmp_path):
    evidence = write(tmp_path, "audit_trace.jsonl", f'{{}}\n{{"detail": "{CONFIGURED_KEY}"}}\n')

    [found] = exposed_keys([evidence], secrets=[CONFIGURED_KEY], root=tmp_path)

    assert found.startswith("audit_trace.jsonl:2 ")
    assert CONFIGURED_KEY not in found


def test_a_key_is_found_in_a_file_redirected_by_powershell(tmp_path):
    evidence = write(tmp_path, "salida.txt", f"primera\r\n{GROQ_KEY}\r\n", encoding="utf-16")

    [found] = exposed_keys([evidence], secrets=[], root=tmp_path)

    assert found.startswith("salida.txt:2 ")


@pytest.mark.parametrize(
    "prose",
    [
        "Ningún archivo contiene patrones de claves (`gsk_`, `sk-or-`, `hf_`, `Bearer `).",
        "Se descarga con hf_hub_download y se manda Bearer authentication.",
        "El header es `Authorization: Bearer <clave>`, y la clave empieza con gsk_…",
        "GROQ_API_KEY=",
    ],
)
def test_naming_a_prefix_is_not_a_leak(prose, tmp_path):
    assert exposed_keys([write(tmp_path, "contratos.md", prose)], secrets=[], root=tmp_path) == []


def test_a_file_meant_for_keys_is_recognized_by_its_name():
    exposed = [
        ".env",
        "frontend/.env.local",
        "Credenciales/groq.txt",
        "pre-implementation-api-key.txt",
        "notas/API_KEY.txt",
        "certs/server.pem",
    ]
    ordinary = [".env.example", "app/environment.py", "docs/contratos.md", "frontend/src/keyboard.ts"]

    assert files_meant_for_keys([*exposed, *ordinary]) == exposed


def test_the_example_file_may_not_fill_in_a_credential():
    example = (
        "# GROQ_API_KEY=ejemplo\nGROQ_API_KEY=\nHF_TOKEN=''\nOPENROUTER_API_KEY=algo\nBJ_MCP_PASSWORD=otra # local\n"
        "MAX_OUTPUT_TOKENS=1500\nDEMO_MODE=0\n"
    )

    assert filled_credentials(example) == ["OPENROUTER_API_KEY", "BJ_MCP_PASSWORD"]


def test_an_env_file_is_read_like_docker_compose_does():
    text = (
        '\ufeff# comentario\n\nGROQ_API_KEY = "abc#1"\r\nexport HF_TOKEN=\'x y\'\nOTRA=valor # nota\nVACIA=\nsuelta\n'
    )

    assert read_env(text) == {"GROQ_API_KEY": "abc#1", "HF_TOKEN": "x y", "OTRA": "valor", "VACIA": ""}

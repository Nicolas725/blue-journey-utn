# Imagen única del backend: la usan los servicios `api`, `mcp` y `tests`.
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /code

# El entorno vive fuera de /code para que el código montado no lo tape.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

COPY . .
RUN uv sync --frozen

# Desde acá, `uv run` usa el entorno ya instalado, sin red ni cambios en el lock.
ENV UV_NO_SYNC=1

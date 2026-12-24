# Servidor MCP en un proceso aparte, único escritor del dominio, y backend en Docker

El servidor **FastMCP** corre como **proceso propio** (Streamable HTTP en `:8001/mcp`, con `/health`) y es **el único que escribe en las tablas de dominio**: la Biblioteca personal, `proposals` y la auditoría, incluidas todas las transiciones de estado de una Propuesta. FastAPI, donde vive el agente, solo lee el dominio y llama al MCP con `fastmcp.Client`. Lo reforzamos con dos roles de PostgreSQL: `bj_mcp` lee y escribe; `bj_api` lee y solo escribe en el schema `langgraph` de los checkpoints ([actualizado](#actualización-24122026): hay un tercer rol, `bj_admin`). Así, "apagar el MCP" se puede demostrar sin apagar la app (Prueba 1) y no hay atajo por el que FastAPI mute datos y se cuele un Botón ciego.

`db`, `mcp` y `api` corren los tres en **`docker compose`**. El frontend (Vite) corre nativo. Lo elegimos porque deja el entorno igual en las tres máquinas y en la evaluación, y porque apagar el MCP pasa a ser `docker compose stop mcp`. Además, en Windows con Smart App Control activo se bloquean las DLL de los drivers de PostgreSQL (`psycopg[binary]`, `asyncpg`), y el event loop por defecto de Windows no es compatible con `psycopg` async. Dentro del contenedor Linux esos dos problemas desaparecen.

## Considered Options

- **MCP montado dentro de FastAPI** (`app.mount("/mcp", mcp.http_app())`): funciona, pero no permite mostrar el MCP apagado con la app viva, y abre la puerta a escrituras directas desde FastAPI.
- **Backend nativo, fuera de Docker** (versión original de la decisión 10 de la hoja de ruta): descartado por el bloqueo de drivers en Windows y por la diferencia de entorno entre máquinas.
- **Desactivar Smart App Control:** descartado, porque en Windows 11 no se puede volver a activar sin reinstalar.

## Consequences

- Cancelar una Propuesta también pasa por una Tool (`cancel_proposal`), porque FastAPI no puede escribir en `proposals`.
- Los scripts de prueba corren nativos sin driver de PostgreSQL: verifican la base con `docker compose exec -T db psql` y el seed corre dentro del contenedor `api`.
- En Windows, el montaje del código necesita `WATCHFILES_FORCE_POLLING=true` para que funcione `--reload`.

## Actualización (24/12/2026)

La decisión no cambia. El equipo pidió completarla en el [registro de discrepancias](../entregas/entrega_2/DISCREPANCIAS.md) (D-22):

- **Los roles de PostgreSQL son tres.** A `bj_mcp` y `bj_api` se suma `bj_admin`, el dueño de la base: crea el esquema y corre el seed. Los permisos de cada uno están en los [contratos (§1)](../contratos/modelo-y-oyentes.md#permisos-por-rol).
- **El contenedor `api` tiene la credencial de `bj_admin`** (`DATABASE_URL_ADMIN`), porque ahí se corre el seed. La API no la usa: se conecta siempre como `bj_api`. La separación de roles protege de un error, no de código que lea esa variable.

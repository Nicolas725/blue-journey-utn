# Notas de desarrollo

Conocimiento operativo verificado contra el código del repositorio que no surge de una lectura rápida. Para levantar el entorno, correr las suites o ejecutar las pruebas del Filtro Gandalf, ver [`AGENT_BOOTSTRAP.md`](../../AGENT_BOOTSTRAP.md) y [`README.md`](../../README.md). El vocabulario de dominio sigue [`GLOSSARY.md`](../../GLOSSARY.md).

## Flujo de trabajo con worktrees y git

- **Corré `git` siempre desde tu propio worktree** (usando el worktree como directorio de trabajo o `git -C <worktree>`). No cambies al checkout principal para inspeccionar otras ramas: consultalas por nombre (`dev`, `ticket/<N>-...`, etc.) desde el mismo worktree.
- **Rama de integración única:** `dev` integra tanto **código** como **documentación** (`Merge ticket #N: <título>`). Cada ticket parte de `dev`; `dev` es también la rama por defecto y cada entrega se marca con un tag sobre `dev`.

## Regla de integración (sin re-correr suites innecesariamente)

1. Quien implementa informa el **SHA exacto del commit** en el que pasaron tanto los controles de verificación locales como ambas suites (backend y frontend).
2. Quien integra verifica que ese SHA sea la punta actual de la rama del ticket y compara el árbol de git resultante del merge contra el árbol de la rama aprobada (`git diff <merge-tree> <branch-tree>` o equivalente sobre el árbol).
3. Si coinciden exactamente, integra (`Merge ticket #N: <título>`) y sube sin volver a correr los controles ni las suites.
4. Si el commit informado no es la punta de la rama o el árbol del merge difiere del aprobado, vuelve a correr los controles locales y ambas suites completas antes de subir.

## Aislamiento del entorno por worktree

Para aislar un worktree vinculado sin pasar variables Compose a mano en cada comando, usá `scripts/worktree_env.py` (solo biblioteca estándar, multiplataforma; se rehúsa a correr en el checkout principal):

- **Armar:** `uv run python scripts/worktree_env.py up` genera `<worktree>/.env` con un `COMPOSE_PROJECT_NAME` propio (`bj-wt-...`), puertos libres que no chocan con los valores por defecto (`8000`, `8001`, `5432`, `5173`), con otros worktrees ni con sockets ocupados en `127.0.0.1` (`API_PORT`, `MCP_PORT`, `DB_PORT`, `WEB_PORT`) y `WATCHFILES_FORCE_POLLING=true`. No sobrescribe un `.env` existente.
- **Copiar claves LLM (opcional):** `uv run python scripts/worktree_env.py up --copy-keys` copia únicamente `GROQ_API_KEY`, `OPENROUTER_API_KEY` y `HF_TOKEN` (si tienen valor) desde el `.env` del checkout principal resuelto por `--git-common-dir`, sin mostrar jamás sus valores en salida ni errores. Sin ese flag no se copia ninguna clave.
- **Desarmar:** `uv run python scripts/worktree_env.py down` ejecuta `docker compose -p <proyecto> down -v --remove-orphans` solo sobre el proyecto de ese worktree y borra `<worktree>/.env` únicamente si Docker termina con éxito. Se niega a bajar el proyecto por defecto (`blue-journey`) y no toca otros worktrees.

## Controles de verificación locales

El punto de entrada único es [`scripts/check.py`](../../scripts/check.py), con dos modos:

- **Modo rápido (por defecto):** `uv run python scripts/check.py` — corre `ruff check app scripts tests`, `mypy app scripts`, Biome (`npm run lint` / `npm.cmd run lint` en `frontend/`) y [`scripts/check_env_vars.py`](../../scripts/check_env_vars.py) (compara `docker-compose.yml` contra `.env.example` y la lista `EXCEPTIONS` documentada con motivo).
- **Modo completo:** `uv run python scripts/check.py --full` — ejecuta los cuatro controles rápidos y agrega la suite de backend (`docker compose run --rm --build tests`) y la suite de frontend (`npm test` / `npm.cmd test` en `frontend/`).

Propaga código de salida distinto de cero e informa qué pasos fallaron si cualquiera de ellos falla. No se instalan git hooks obligatorios (`pre-commit` / `pre-push`): los controles y las suites se ejecutan explícitamente antes de informar el commit aprobado para integrar. En un worktree armado con `scripts/worktree_env.py up`, `docker compose` lee automáticamente `<worktree>/.env`, sin necesidad de exportar variables de entorno a mano.

## Entorno

- `mcp` **no se recarga solo** cuando cambia el código: `docker-compose.yml` lo levanta con `python -m app.mcp_server` sin `--reload` (a diferencia de `api`, que sí corre con `--reload`).
- Un servicio en ejecución **no ve los cambios de `.env`** hasta que se lo recrea con `docker compose up -d`. En cambio, `docker compose run` sí lee el `.env` actual, así que probar ahí no dice nada del contenedor que ya estaba corriendo.
- `docker-compose.yml` no usa `env_file:`: toda variable nueva que necesita un servicio debe declararse explícitamente en `environment:` como `${VAR:-valor}`.
- Con `MCP_ENABLED=false`, `/health` de `mcp` responde `503` y el healthcheck lo marca como *unhealthy*: en ese caso no sirve `docker compose up --wait`.
- Los scripts de `db/init/` corren solo cuando se crea la base: un cambio en `30-grants.sql` no llega a una base que ya existe. Las creadas antes de [#75](https://github.com/Nicolas725/blue-journey-utn/issues/75) todavía dejan que `bj_mcp` modifique `audit_log`. Para quitarle ese permiso sin perder datos, con `db` levantado:

  ```bash
  docker compose exec -T db psql -U bj_admin -d blue_journey -c "REVOKE UPDATE ON audit_log FROM bj_mcp;"
  ```

  No hace falta reiniciar ningún servicio, y repetirlo no cambia nada. La suite de backend no lo necesita: crea su propia base en cada corrida.

## Tests de backend

- En `tests/conftest.py`, cada worker de `pytest-xdist` (con tope `MAX_AUTO_WORKERS = 4`) aísla su propia base `blue_journey_<worker>_test` (la base se elimina y recrea una sola vez por sesión). Al inicio de la sesión se corre `seed()` una vez para poblar el esquema `seed_snapshot`; en cada test se trunca `public` y se restaura desde `seed_snapshot` (ajustando la secuencia de `album_relations`), **pero sin tocar `langgraph`**: los checkpoints persisten entre tests dentro de la misma sesión de cada worker.
- Existen fixtures para el MCP y cada falla en `tests/conftest.py`: tanto `mcp_url` (`MCP_ENABLED="true"`, actualiza `os.environ["MCP_URL"]` y lo restaura al terminar) como `disabled_mcp_url` (`MCP_ENABLED="false"`) usan puertos efímeros libres (`free_port()`); además están `stopped_mcp_url` (puerto efímero sin proceso escuchando), `hung_mcp_url` (socket que acepta y nunca responde) y `failing_mcp` (proxy `FailingMcp` de `tests/failing_mcp.py`, que parchea `MCP_URL`).
- El fixture automático (`autouse=True`) `llm` en `tests/conftest.py` apunta `FALLBACK_CHAIN="groq"`, `GROQ_BASE_URL` y `GROQ_API_KEY="stub-key"` al stub de `tests/llm_stub.py`, impidiendo llamadas a proveedores reales. `running_llm_stub()` crea proveedores adicionales.
- `audit_after_skill()` (`tests/database_rows.py`) no incluye los `LLM_ANSWERED`, salvo con `with_llm_answers=True`: así cada test compara lo suyo. Quién contestó se prueba en `tests/test_llm_fallback.py`.
- `MCP_URL` se lee desde `os.environ` en cada llamada (`is_mcp_enabled()` y `ask_server()` en `app/api/mcp.py`), así que en los tests alcanza con `monkeypatch.setenv`.

## Tests de frontend

- MSW es la **versión 3** (`"msw": "^3.0.13"` en `frontend/package.json`). La opción `onUnhandledFrame: 'error'` está configurada en `frontend/tests/setup.ts`; los handlers por defecto y el registro `requests` están en `frontend/tests/server.ts`; y las acciones compartidas (`chooseListener`, `tab`, `panel`, `select`, `sentTo`) están en `frontend/tests/actions.ts`.
- jsdom no se comporta como Chrome (por ejemplo, `frontend/tests/setup.ts` mockea `window.scrollTo = vi.fn()` porque jsdom no renderiza): un stub tiene que devolver lo mismo que el navegador, y todo cambio de UI se inspecciona en un navegador real.

## API y MCP

- Al MCP se entra únicamente por `app/api/mcp.py`. `McpDisabled` se maneja de forma global en `app/api/main.py` (`cowork.answer_mcp_disabled`) como `503 mcp_disabled`, de modo que los flujos no la capturan.
- Un `confirm_*` que se cortó por tiempo o desconexión de protocolo (`McpAnswerLost`, subclase de `McpDisabled`) **pudo haberse guardado igual**: `/cowork/approve` responde aclarando que no se sabe si la decisión llegó a aplicarse.
- Los endpoints `/cowork/*` usan `require_turn_listener` y el pool (`app/api/cowork.py`), liberando la conexión antes de esperar al LLM. Los endpoints de lectura (`app/api/albums.py`, `app/api/library.py`) usan `CurrentListener` con conexión por pedido.
- La auditoría se registra con `log_event` desde FastAPI (`Turn.record` en `app/api/turn.py`) y con `record_event(connection, event)` (`app/mcp_server/audit.py`) dentro de una Tool, compartiendo la transacción del llamador.

## Agente

- El estado del grafo (`AgentState` en `app/agent/state.py`) guarda solo datos JSON. `raw_output` es un `str` de primer nivel en el estado (no necesita ir envuelto en un diccionario); lo que evita que el carácter nulo (`U+0000`) rompa el checkpoint en JSONB es quitarlo explícitamente en `app/agent/graph.py` (`raw_output.replace("\0", "")`). En entradas HTTP, `StorableText` (`app/contracts/text.py`) rechaza `\x00` y sustitutos UTF-16 sueltos.
- Al reanudar el grafo (`app/api/skill_flows.py`) se pasa `context=decision` (instancia de `Decision`, definida en `app/agent/state.py`), **no** `AgentContext`: la vuelta ya terminó.
- `turn.settle()` se llama justo antes de `propose_*` (`app/agent/library_change.py`) para que una **Propuesta** ya guardada no termine en `time_limit` (también se invoca automáticamente en `Turn.record()` cuando la etapa está en `OUTCOMES`).
- Al agregar una skill nueva: registrarla en `OUTPUT_MODELS` (`app/agent/graph.py`) y, si suma una nueva razón de **Abstención**, en `ABSTENTION_MESSAGES`. Si modifica la **Biblioteca personal**, registrarla en `LIBRARY_OPERATIONS` (`app/agent/library_change.py`). Las rutas `after_gathering` y `after_checking` de `app/agent/graph.py` no enumeran skills individuales: ramifican por `"abstention" in state`, `"output" not in state` y `changes_the_library(runtime)`. Solo si se incorpora un tipo de flujo distinto hace falta tocar `choose_gathering` / `after_checking`.

## LLM real y pruebas

- `openai/gpt-oss-20b` en Groq requiere `options={"reasoning_effort": "low"}` y `output_tokens_parameter="max_completion_tokens"` (`app/agent/providers.py`) porque los tokens de razonamiento comparten el límite de salida (`1.500` tokens por defecto).
- `openrouter` usa `nvidia/nemotron-3.5-super-vl:free` con `options={"reasoning": {"enabled": False}}`. Los modelos `:free` comparten el cupo de su proveedor de fondo: el 24/12/2026, `google/gemma-4-31b-it:free` y `particle-ai/particle-1:free` contestaron `429` («temporarily rate-limited upstream») con la cuenta sin usar. Antes de cambiar de modelo, mirá en `https://openrouter.ai/api/v1/models` que declare `structured_outputs`, que `reasoning.mandatory` sea `false` y que no tenga `expiration_date`.
- La cuota gratuita observada en Groq es de ~`8.000` TPM. `tests/test_recommend_albums.py` acota el pedido más pesado a `characters < 6500 * 3` (estimando ~`6.500` tokens de entrada para dejar margen a los `1.500` de salida). Las pruebas separan cada vuelta real un minuto mediante `wait_for_llm_quota()` (`scripts/proof_kit/proof.py`, configurable con `PROOF_LLM_PAUSE_SECONDS`, `60` por defecto).
- **Cuánta cuota de Groq queda.** Los límites son de la organización, no de la clave ni de la base: también gastan los demás integrantes y los otros worktrees.
  - **Pedidos por día y tokens por minuto:** los headers de cada respuesta. Quedan en `diagnostics` de `LLM_ANSWERED`, `LLM_FALLBACK` y `LLM_UNAVAILABLE` ([contratos §10](../contratos/errores-y-auditoria.md#etapas-stage)), en `audit_log` y en el log del servidor (`docker compose logs api`). El 25/12/2026 informaban 100 pedidos por día y 8.000 tokens por minuto para `openai/gpt-oss-20b`. El cupo diario no se renueva de golpe: cada pedido usado sumó 864 s (un día dividido 100) a `requests_per_day_reset_seconds`, que es lo que falta para volver a tenerlo completo.
  - **Tokens por día:** Groq no dice cuántos quedan. El límite de la cuenta se ve en `https://console.groq.com/settings/limits`. Lo gastado se estima sumando los `LLM_ANSWERED` de las últimas 24 h, que solo cuenta lo registrado en esa base, así que es un mínimo:

    ```bash
    docker compose exec db psql -U bj_admin -d blue_journey -c "SELECT count(*) AS respuestas, sum((detail->>'input_tokens')::int + (detail->>'output_tokens')::int) AS tokens FROM audit_log WHERE stage = 'LLM_ANSWERED' AND detail->>'provider' = 'groq' AND ts > now() - interval '24 hours'"
    ```

  - **Cuando se pasa un límite**, `exceeded_limit` dice cuál fue y, si Groq los informa, cuánto se usó y cuánto pedía la llamada. Es el único momento en que se conoce el uso diario real de tokens.
- Ensayo sin gastar cuota: `FALLBACK_CHAIN=ollama`, `OLLAMA_BASE_URL=http://host.docker.internal:<puerto>/v1` (Ollama no exige clave y `docker-compose.yml` declara `extra_hosts: host.docker.internal:host-gateway` para Linux), `PROOF_LLM_PAUSE_SECONDS=0` y un stub compatible con OpenAI en la máquina host.
- Si el modelo responde con una **Abstención** (`llm_abstained`) en una prueba con LLM real, la prueba queda `FALLIDA` y se vuelve a correr: el control no se afloja (ver también [`README.md`](../../README.md)).
- La Prueba 4 corre última (`scripts/run_all_proofs.py`): exporta la auditoría de toda la corrida y busca claves en los 4 reportes.

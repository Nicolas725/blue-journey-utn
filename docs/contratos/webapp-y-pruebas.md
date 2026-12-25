# Contratos — Webapp y escenarios de prueba

> [← Índice de contratos](../contratos.md)

## 12. Webapp: qué pedido emite cada control

Resuelve [Definir cómo se ve la webapp](https://github.com/Nicolas725/blue-journey-utn/issues/13). El prototipo de referencia (descartable, nunca se mergea) está en la rama [`prototype/webapp`](https://github.com/Nicolas725/blue-journey-utn/tree/prototype/webapp/frontend/prototype).

**Disposición.** Arriba están las pestañas (Catálogo, Mi Biblioteca y Recomendaciones), el indicador del agente y el Selector de Oyente. En el centro va la vista. A la derecha hay un **panel de Co-Work fijo** con la selección (hasta 5), los botones de acción, la barra de intención y los avisos.

| Control | Dónde aparece | Qué manda |
|---|---|---|
| **Agregar a mi biblioteca (n)** | `catalog`, `recommendations`, `album_detail`, si algún seleccionado no está en la Biblioteca personal | `POST /cowork/intent` con `human_intent: "agregá los discos seleccionados a mi biblioteca"` |
| **Quitar de mi biblioteca (n)** | `personal_library`, `album_detail`, si algún seleccionado está en la Biblioteca personal | `POST /cowork/intent` con `human_intent: "quitá los discos seleccionados de mi biblioteca"` |
| **Barra de intención** + **Pedir al agente** | siempre | `POST /cowork/intent` con el texto del Oyente. Es la vía de las Recomendaciones; la sugerencia «Recomendame discos parecidos» solo completa el texto. |
| **máx. recomendaciones** (1–5, 3 por defecto) | panel de Co-Work | `constraints.max_recommendations` |
| **Aprobar** / **Cancelar** | modal de la Propuesta | `POST /cowork/approve` con `approved: true` / `false` |

- **Los botones no son Botones ciegos.** Mandan el mismo `IntentRequest` que la barra, con un `human_intent` fijo. El router elige la skill por las palabras clave del [§11](skills-y-mcp.md#11-skills-router-y-mcp-resources) y el agente arma la Propuesta. `n` cuenta los seleccionados que cambiarían: es una ayuda visual, y la compuerta de verdad sigue siendo la del agente (`already_in_library` / `not_in_library`).
- **`current_view`** es la vista en la que está el Oyente al tocar el control. La ficha abierta cuenta como `album_detail`.
- **Selección.** Se mantiene al cambiar de pestaña. Se vacía al recibir Recomendaciones y al resolver una Propuesta. Cambiar de Oyente también la vacía ([§2](modelo-y-oyentes.md#2-oyentes-y-selector-de-oyente)).
- **Recomendaciones.** Al llegar, la webapp pasa a esa vista y la página vuelve arriba. La vista muestra primero sobre qué se pidieron: el `human_intent` y los álbumes de `selected_ids`, con tapa. Abajo va la lista, cada una con su explicación y su `evidence`: se ven los 5 primeros caminos y el resto queda plegado. Si se pidieron sobre más de un álbum, cada camino dice de cuál sale («Con Kind of Blue · …»). Los caminos `same_style` dicen «Mismo estilo (clasificación de Blue Journey)»: los estilos los asignó el equipo, y el enlace lleva al disco, no a algo que respalde el estilo. Las que ya están en la Biblioteca personal se marcan y no se pueden tildar.
- **Propuesta (`HITL_DIFF_CARD`) en un modal.** Mientras el agente trabaja, el botón dice «El agente prepara la Propuesta…». Después se abre un modal con `human_summary`, la tabla de `diffs` y el `json_patch` plegado como "detalle técnico".
  - El modal **solo se cierra con Aprobar o Cancelar**: no tiene ✕, y Esc o un clic afuera no hacen nada.
  - Si `/cowork/approve` falla (por ejemplo, `503 mcp_disabled`), el error aparece dentro del modal y se puede volver a decidir. Con un error a la vista, el modal ya no dice que no cambió nada: puede no saberse ([§6](aprobacion-y-patch.md#6-post-coworkapprove)).
  - Si la respuesta es `patch_conflict`, la Biblioteca personal además se vuelve a leer: cambió en otro lado.
  - Los únicos errores que cierran el modal son `proposal_already_resolved` y `unknown_proposal`. Ya no hay nada que decidir: el modal se cierra, la selección se vacía, el error va al panel y la Biblioteca personal se vuelve a leer.
  - La barra de arriba queda por encima del fondo del modal, así el Oyente puede cambiar de Oyente sin decidir ([§2](modelo-y-oyentes.md#2-oyentes-y-selector-de-oyente)). El resto de la pantalla, también las pestañas, no recibe clics ni foco.
- **Después de `COMMITTED`** la webapp aplica el `json_patch` sobre la Biblioteca personal que tiene en memoria ([§7](aprobacion-y-patch.md#7-json-patch)) y pasa a **Mi Biblioteca**.
  - Al agregar, resalta como «Nuevo» los álbumes de los `path` de las operaciones `add` del patch (no los que tenía seleccionados) y la página baja hasta el primero. La marca dura hasta que sale de Mi Biblioteca.
  - Si la Biblioteca personal todavía no cargó o su lectura falló, no hay sobre qué aplicar el patch: se vuelve a leer.
  - Al quitar, muestra en el panel un aviso con lo que se quitó («Quitaste Folk Singer de tu Biblioteca personal.»). Las marcas «Nuevo» que hubiera siguen.
- **Abstención, `no_skill` y errores** se muestran como avisos en el panel, nunca en el modal (salvo el error de una aprobación).

## 13. Escenarios de prueba y evidencia

Resuelve [Definir los escenarios de prueba](https://github.com/Nicolas725/blue-journey-utn/issues/14). Define los scripts reproducibles que verifican las 4 pruebas del Filtro Gandalf y generan la evidencia en `docs/pruebas/`.

### Convenciones generales

- **Nombres de los scripts (`scripts/`):** todo el código va en inglés, con prefijo `proof_` (evita colisión con el descubrimiento automático de `pytest`):
  - `scripts/proof_1_zero_blind_buttons.py`
  - `scripts/proof_2_contextual_skills.py`
  - `scripts/proof_3_hitl_diff_patch.py`
  - `scripts/proof_4_traceability_fallback.py`
  - `scripts/export_audit_trace.py` (vuelca `audit_log` a `docs/pruebas/audit_trace.jsonl`)
  - `scripts/run_all_proofs.py` (borra la evidencia de la corrida anterior, ejecuta los 4 scripts en secuencia, corta si alguno falla y sale con `0` solo si los 4 quedan `APROBADA`)
  - `scripts/proof_kit/`: lo que comparten las 4 pruebas (preparación y reseteo, pedidos, consultas, servicios, reporte y veredicto)
- **Ejecución nativa sin driver de PostgreSQL:** corren con `uv run python scripts/<script>.py` fuera de Docker ([ADR 0002](../adr/0002-mcp-proceso-aparte-unico-escritor.md)). Usan `httpx` para llamar a la API, `jsonpatch` para verificar parches y `docker compose exec -T db psql` para comprobar la base.
- **Oyente y aislamiento de estado:** los 4 scripts actúan como el Oyente `ariel` (`X-Listener-Id: ariel`). Cada script es autocontenido y puede correr solo o en cualquier orden: al arrancar resetea únicamente la `personal_library` (a `kind-of-blue-1959` y `folk-singer-1964`) y las `proposals` de `ariel` vía `docker compose exec -T db psql`, sin borrar `audit_log`; las verificaciones de auditoría filtran por los `trace_id` de la propia corrida.
- **Overrides temporales en Docker Compose sin tocar `.env`:** `docker-compose.yml` declara defaults sobreescribibles (`MCP_ENABLED: ${MCP_ENABLED:-true}`, `DEMO_MODE: ${DEMO_MODE:-0}`, `FALLBACK_CHAIN: ${FALLBACK_CHAIN:-groq,openrouter,huggingface,ollama}`, `TURN_TIMEOUT_SECONDS: ${TURN_TIMEOUT_SECONDS:-60}`), y también los demás Hard Stops: `MAX_LLM_CALLS` (2), `LLM_TIMEOUT_SECONDS` (20), `MAX_OUTPUT_TOKENS` (1500) y `MAX_CANDIDATES` (8). Cuando un script necesita cambiar una variable, recrea solo el servicio afectado pasando el override en el entorno del subproceso (`docker compose up -d --force-recreate --no-deps mcp` o `api`), espera a `/health` (hasta 15 s) y restaura la configuración normal en un bloque `finally`. Ningún script modifica `.env`.
- **Con qué servicios habla cada prueba:** los del proyecto y los puertos que elige Docker Compose, con las variables de la terminal primero y `.env` después. Al arrancar, el script deja `mcp` y `api` con esa configuración (no recrea lo que ya la tiene), así también se recupera de una corrida anterior que murió sin restaurar. Restaurar es volver a esa misma configuración, también después de una aserción fallida o de Ctrl+C.
- **La primera aserción que falla corta la prueba:** lo que sigue dependería de un estado que no es el esperado. El script restaura los servicios, escribe el reporte con `FALLIDA` y sale con código distinto de `0`.
- **0 filas modificadas:** se comparan las tablas enteras, de todos los Oyentes, con el `xmin` de cada fila. Así se ve hasta un `UPDATE` que deja los mismos valores.
- **Cuota gratuita del proveedor LLM:** antes de cada vuelta que usa el modelo de verdad, el script espera hasta que pasen 60 s desde la última respuesta del modelo registrada en `audit_log` (`LLM_ANSWERED`). La vuelta que contesta OpenRouter en la Prueba 4 no espera: su límite es de 20 pedidos por minuto. `PROOF_LLM_PAUSE_SECONDS` cambia esa pausa (`0` si tu proveedor no la necesita).
- **Sin secretos:** lo que va a la consola y a los archivos pasa por un único punto (`Output`), que oculta los valores de las claves configuradas y los patrones de la auditoría anti-leak.
- **Ocultar una clave no la aprueba:** al terminar, cada prueba busca claves en lo que contestaron los servicios (las respuestas enteras, los Resources, las filas de `psql` del reporte y, en la Prueba 4, las de `audit_log`) tal como llegó, antes de ocultarlas. Si encuentra una, queda `FALLIDA` y dice en qué respuesta o archivo y en qué línea, nunca cuál es. En `docs/pruebas/` queda oculta igual. Esta verificación corre aunque otra ya haya fallado.
- **Mocks de fallo bajo `DEMO_MODE=1`:** en `api` se habilitan dos endpoints de prueba solo cuando `DEMO_MODE=1`:
  - `POST /mock-llm/v1/chat/completions` (proveedor `mock429`): responde siempre `429` con `retry-after: 30` y `{"error": {"message": "simulated rate limit", "type": "rate_limit_exceeded"}}`. Con `GROQ_BASE_URL=http://127.0.0.1:8000/mock-llm/v1`, el que recibe ese `429` es el proveedor `groq`.
  - `POST /mock-slow/v1/chat/completions` (proveedor `mockslow`): tarda 5 s más que `LLM_TIMEOUT_SECONDS`. Con un `TURN_TIMEOUT_SECONDS` menor provoca `503 time_limit`; si no, provoca la rotación por timeout.
  - Para que estos llamados locales a `127.0.0.1:8000` dentro del mismo contenedor no bloqueen el *event loop* de uvicorn, el cliente LLM de `api` usa `AsyncOpenAI` (o se ejecuta fuera del *event loop* en un threadpool).

### Prueba 1 — Cero Botones Ciegos y apagado del MCP (`proof_1_zero_blind_buttons.py`)

Valida las dos capas de defensa pedidas por la consigna: proceso MCP detenido (demuestra que FastAPI no tiene escrituras locales ni atajos a PostgreSQL) y flag `MCP_ENABLED=false` (demuestra el freno lógico en `/health` y en el middleware `on_call_tool` dentro del único escritor). Antes comprueba que nada más puede escribir.

La tabla de escrituras del reporte muestra solo agregar y quitar de la Biblioteca personal. Corregir preferencias, resolver discrepancias y publicar en el catálogo quedan fuera del alcance, y el reporte lo dice.

1. **Solo las operaciones del agente aceptan cambios:**
   - en `GET /openapi.json`, las únicas rutas que no son `GET` son las de `/cowork/*`. Los dos simuladores de `DEMO_MODE` no figuran ahí, y el reporte lo aclara. La prueba solo ve las rutas publicadas: que no haya otra oculta lo comprueba la suite, que recorre las reales (`tests/test_proof_1.py`);
   - en PostgreSQL, el rol `bj_api` solo tiene `SELECT` sobre las tablas de `public`. Cuenta también un permiso sobre una sola columna o dado a todos los roles.
2. **Precondición (MCP encendido):** verificar `GET /api/agent-status` → `{"mcp_enabled": true}`, crear una Propuesta pendiente (`AWAITING_HUMAN_APPROVAL`) para `ariel` (por ejemplo sobre `a-love-supreme-1965`) y tomar un snapshot de `personal_library` y `proposals` vía `psql`.
3. **Apagado por detención (`docker compose stop mcp`):**
   - `GET /api/agent-status` → `{"mcp_enabled": false}`.
   - Lecturas vivas: `GET /api/library` y `GET /api/albums` responden `200`.
   - `POST /cowork/intent` (pedido de Recomendación, y pedidos de agregar y de quitar con el `human_intent` fijo de la webapp, [§12](#12-webapp-qué-pedido-emite-cada-control)) y `POST /cowork/approve` sobre la Propuesta pendiente responden `503` con `detail.reason == "mcp_disabled"`.
   - Snapshot posterior en `psql`: 0 filas modificadas en `personal_library` y `proposals`.
4. **Apagado lógico (`MCP_ENABLED=false`):** recrear `mcp` con `MCP_ENABLED=false` y repetir todas las verificaciones del paso 3. Además:
   - una Tool llamada directo al servidor MCP, sin pasar por la API, se rechaza;
   - las mutaciones REST directas (`POST` / `DELETE /api/library`) devuelven `405` o `404` (sin Botones ciegos).
5. **Restauración (`finally`):** levantar `mcp` con `MCP_ENABLED=true` y confirmar `GET /api/agent-status` → `{"mcp_enabled": true}`.

### Prueba 2 — Selección contextual y carga dinámica de skill (`proof_2_contextual_skills.py`)

Ejecuta los 5 casos de enrutamiento contra `POST /cowork/intent` y verifica en `audit_log` (por `trace_id`) que en cada vuelta se carga como máximo una `SKILL.md` y que los MCP Resources responden filtrados por `selected_ids`:

1. **`recommend_albums`:** `current_view: "album_detail"`, `selected_ids: ["kind-of-blue-1959"]`, `human_intent: "recomendame discos parecidos a este"`, `constraints: {"max_recommendations": 3}` → `200 recommendations` con `evidence` conectada a `kind-of-blue-1959` (sin discos ya presentes en la Biblioteca personal) y exactamente un evento `SKILL_LOADED` (`recommend_albums`).
2. **`add_to_library`:** `current_view: "recommendations"`, seleccionando un álbum devuelto en el caso 1 (o del Catálogo semilla fuera de la Biblioteca personal), `human_intent: "agregá los discos seleccionados a mi biblioteca"` → `200 proposal`, `SKILL_LOADED = add_to_library`, y 0 cambios en `personal_library`.
3. **`remove_from_library`:** `current_view: "personal_library"`, `selected_ids: ["folk-singer-1964"]`, `human_intent: "quitá los discos seleccionados de mi biblioteca"` → `200 proposal`, `SKILL_LOADED = remove_from_library`, y 0 cambios en `personal_library`.
4. **`no_skill` (`cause: "none"`):** texto sin disparadores (ej. `"hola, ¿cómo andás?"`) → `200 no_skill`, `ROUTER_NO_SKILL` con `cause: "none"` y cero `SKILL_LOADED`.
5. **`no_skill` (`cause: "ambiguous"`):** en `catalog`, combinando disparadores de dos skills (ej. `"recomendame y agregá a mi biblioteca"`) → `200 no_skill`, `ROUTER_NO_SKILL` con `cause: "ambiguous"` y cero `SKILL_LOADED`.
6. **Resources filtrados:** leer `bluejourney://album/{album_id}/candidates` directo del servidor MCP para la selección del caso 1 y para otra (`folk-singer-1964`): todos los caminos salen del álbum pedido, cada selección trae candidatos que la otra no trae, y la `evidence` del caso 1 es, camino por camino, la del Resource de `kind-of-blue-1959`.

### Prueba 3 — Freno HITL con diff exacto y JSON Patch (`proof_3_hitl_diff_patch.py`)

Verifica los 3 flujos HITL (alta aprobada, alta cancelada y baja aprobada) y 2 resguardos de autorización/idempotencia:

1. **Alta aprobada (`add_to_library` → `approved: true`):** guardar el documento `GET /api/library` previo; Fase 1 devuelve `HITL_DIFF_CARD` (`AWAITING_HUMAN_APPROVAL`, `current_value: false`, `proposed_value: true`, `json_patch` con `op: "add"` y `added_at: null`); verificar en `psql` que `personal_library` sigue intacta; Fase 2 devuelve `COMMITTED` con `added_at` real; comprobar que aplicar ese `json_patch` con `jsonpatch` sobre el documento previo produce exactamente el `GET /api/library` posterior y que `psql` muestra la fila con el `proposal_id` correspondiente.
2. **Resguardo de propiedad (`403`) + alta cancelada (`add_to_library` → `approved: false`):** crear una Propuesta para `ariel` sobre otro álbum fuera de la Biblioteca personal; intentar aprobarla con `X-Listener-Id: nicolas` y `reviewed_by: "nicolas"` → `403 forbidden_listener` (la Propuesta sigue en `AWAITING_HUMAN_APPROVAL`); luego cancelarla como `ariel` (`approved: false`) → `CANCELLED_BY_HUMAN`, con `proposals.status = 'CANCELLED_BY_HUMAN'` y `personal_library` intacta en `psql`.
3. **Baja aprobada (`remove_from_library` → `approved: true`):** quitar el disco agregado en el flujo 1; verificar `current_value: true → proposed_value: false`, `op: "remove"`, `personal_library` intacta antes de aprobar, aplicación exacta del `json_patch` sobre `GET /api/library` y fila eliminada en `psql` tras `COMMITTED`.
4. **Resguardo de idempotencia (`409`):** reintentar `POST /cowork/approve` sobre la Propuesta ya `COMMITTED` del flujo 1 → `409 proposal_already_resolved`.

### Prueba 4 — Trazabilidad punta a punta, failover multi-proveedor y anti-leak (`proof_4_traceability_fallback.py`)

Necesita `GROQ_API_KEY` y `OPENROUTER_API_KEY`. Si falta una, la prueba queda `FALLIDA` y dice cuál, antes de reiniciar los datos de `ariel`, recrear servicios o llamar a un proveedor.

1. **Failover determinístico ante `429`:** recrear `api` con `DEMO_MODE=1` y `FALLBACK_CHAIN=mock429,groq,openrouter,huggingface,ollama`; pedir una Recomendación y verificar `200 recommendations` + eventos `LLM_FALLBACK` (`mock429 → groq`), `LLM_ANSWERED` de `groq` con su modelo y sus tokens, y `RECOMMENDATIONS_DELIVERED` bajo el mismo `trace_id`.
2. **Un segundo proveedor real (`groq → openrouter`):** recrear `api` con `DEMO_MODE=1`, `FALLBACK_CHAIN=groq,openrouter` y `GROQ_BASE_URL` apuntando al mock; pedir una Recomendación y verificar lo mismo, ahora con `LLM_FALLBACK` de `groq` a `openrouter` y `LLM_ANSWERED` de `openrouter`. El reporte aclara que el `429` de Groq es simulado y que OpenRouter es el servicio real.
3. **Agotamiento de cadena (`503 llm_unavailable`):** recrear `api` con `DEMO_MODE=1` y `FALLBACK_CHAIN=mock429`; pedir una Recomendación y verificar `503` con `detail.reason == "llm_unavailable"` + evento `LLM_UNAVAILABLE`.
4. **Límite de tiempo de vuelta (`503 time_limit`):** recrear `api` con `DEMO_MODE=1`, `FALLBACK_CHAIN=mockslow` y `TURN_TIMEOUT_SECONDS=2`; pedir una Recomendación y verificar `503` con `detail.reason == "time_limit"` + evento `HARD_STOP`.
5. **Restauración (`finally`):** restaurar `api` con su configuración normal y esperar `/health`.
6. **Trazabilidad punta a punta y exportación:** ejecutar un ciclo HITL completo (Propuesta + Aprobación), invocar `scripts/export_audit_trace.py` para generar `docs/pruebas/audit_trace.jsonl` y validar que ese `trace_id` encadena `INTENT_RECEIVED` → `SKILL_LOADED` → `HITL_PROPOSAL_CREATED` → `HITL_APPROVED` → `MCP_TOOL_COMMITTED` con `selected_ids`, `skill_version`, `mcp_tool`, `reviewed_by` y `json_patch`.
7. **Auditoría anti-leak automatizada:** verificar con `git ls-files` que ni `.env` ni `Credenciales/` están versionados, que `.gitignore` los excluye, que `.env.example` no le da valor a ninguna credencial y que ningún archivo en `docs/pruebas/` contiene claves (`gsk_`, `sk-or-`, `hf_`, `Bearer `).
   - **Qué es una clave expuesta:** un token con forma de clave, o el valor de una de las claves configuradas (las de `.env` y las que reciben los servicios), tenga la forma que tenga. Nombrar un prefijo en un texto no lo es.
   - **Más allá de la evidencia:** la misma búsqueda pasa por todo lo versionado y lo que `git add` agregaría. Ahí tampoco puede haber un archivo que por su nombre guarde claves (`.env.*` salvo `.env.example`, `*api-key*`, `*.pem`).
   - **Si encuentra una,** la prueba queda `FALLIDA` e informa archivo y línea, nunca la clave. El reporte de la propia Prueba 4 se guarda antes de buscar, así también se revisa. Como esos archivos ya pasaron por `Output`, las filas de `audit_log` se revisan además antes de ocultarlas (ver «Ocultar una clave no la aprueba»).

### Formato de la evidencia en `docs/pruebas/`

- Cada script genera automáticamente su archivo Markdown en español al finalizar:
  - `docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md` (incluye la tabla de escrituras migradas desde Entrega 1)
  - `docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md`
  - `docs/pruebas/PRUEBA_3_FRENO_HITL_DIFF.md`
  - `docs/pruebas/PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md`
- Cada `.md` sigue la estructura del solucionario del Filtro Gandalf: fecha/hora de corrida, payloads y respuestas JSON reales (sin secretos), verificación de `psql` y veredicto explícito (`APROBADA` / `FALLIDA`). Si falla alguna aserción, el script igualmente deja constancia y sale con código distinto de `0`.
- Cada corrida reescribe su reporte. Se versiona solo la evidencia de una corrida completa de las 4 pruebas, nunca la de una corrida suelta.
- `docs/pruebas/` contiene únicamente estos 4 `.md` y `docs/pruebas/audit_trace.jsonl` (no existe `docs/pruebas/img/`). El informe lleva 4 capturas obligatorias de la webapp real, en `docs/entregas/entrega_2/img/`: el `503` con el agente apagado, la selección de discos con sus Recomendaciones, la Propuesta con el diff, y Mi Biblioteca después de aprobar.

# Contratos — Modelo de dominio, Oyentes e Ids

> [← Índice de contratos](../contratos.md)

Especificación de los contratos Pydantic, del JSON Patch y de la línea de `audit_trace`. Resuelve el punto **H** de la hoja de ruta ([Definir los contratos Pydantic y el evento de auditoría](https://github.com/Nicolas725/blue-journey-utn/issues/11)).

- **Idioma:** todo el código va en inglés: identificadores, claves y valores del JSON, tablas y columnas de la base, nombres de skills y de Tools. Los textos para humanos van en español: el glosario, el informe, los tickets y los `message` que lee el Oyente.
- **Dónde va el código:** los modelos Pydantic viven en `app/contracts/` y los comparten FastAPI, el MCP y los scripts de prueba, sin copias. Fuera de ahí solo hay configuración interna de la API, que nadie más lee: los Hard Stops (`HardStops`, en `app/agent/hard_stops.py`) y el frontmatter de una `SKILL.md` (`Skill` y `Triggers`, en `app/api/skills.py`).
- **Validación:** todos los modelos de entrada usan `extra="forbid"`. Un pedido mal formado responde `422` (la validación estándar de FastAPI) sin llamar al LLM. También si un texto trae algo que PostgreSQL no puede guardar: el carácter nulo (`\u0000`) o un sustituto UTF-16 suelto (`\ud800`).

## 1. Mapeo dominio → código

El glosario usa los términos del dominio en español. Este es el nombre de cada uno en el código.

| Dominio (`GLOSSARY.md`) | Código |
|---|---|
| Oyente | `listener` |
| Selector de Oyente | `ListenerSelector` (componente React) + `GET /api/listeners` |
| Biblioteca personal | `personal_library` (tabla); `library` en JSON |
| Catálogo semilla | `seed_catalog` (`db/seed/seed_catalog.json`) |
| Recomendación | `recommendation` |
| Propuesta | `proposal` |
| Abstención | `abstention` |
| Botón ciego | `blind_button` (solo en pruebas y documentación) |

### Skills, Tools MCP y nodos del grafo

| Antes | Ahora |
|---|---|
| skill `recomendar_albumes` | `recommend_albums` |
| skill `agregar_a_biblioteca` | `add_to_library` |
| Tool `proponer_agregar_a_biblioteca` | `propose_add_to_library` |
| Tool `confirmar_agregar_a_biblioteca` | `confirm_add_to_library` |
| Tool `cancelar_propuesta` | `cancel_proposal` |
| Tool `registrar_evento` | `log_event` |
| patrón `proponer_X` / `confirmar_X` | `propose_X` / `confirm_X` |
| nodo `freno_humano` | `human_gate` |
| Resource `bluejourney://biblioteca/{usuario_id}` | `bluejourney://library/{listener_id}` |
| Resource `bluejourney://album/{album_id}` | sin cambios |
| — | **(nueva)** skill `remove_from_library` |
| — | **(nueva)** Tools `propose_remove_from_library` y `confirm_remove_from_library` |
| — | **(nuevo)** Resource `bluejourney://album/{album_id}/candidates` |
| `sin_skill` | `no_skill` |
| `llm_no_disponible` / `limite_tiempo` | `llm_unavailable` / `time_limit` |
| `app/contratos/` | `app/contracts/` |
| `db/seed/catalogo_semilla.json` | `db/seed/seed_catalog.json` |

### Tablas y columnas

Renombra el modelo de [Definir el modelo de datos y el Catálogo semilla](https://github.com/Nicolas725/blue-journey-utn/issues/7). Las columnas marcadas como **(nueva)** las agrega este ticket. Los roles `bj_admin`, `bj_mcp` y `bj_api` y los slugs `TEXT` quedan igual. Los permisos vigentes están en [Permisos por rol](#permisos-por-rol).

El contenedor `api` recibe `DATABASE_URL_ADMIN` (`bj_admin`) porque ahí se corre el seed (`docker compose exec api uv run python -m app.seed`), y `app/seed.py` es el único código que la lee. La API y el agente se conectan siempre con `DATABASE_URL_API` (`bj_api`), que no puede escribir datos del dominio ([ADR 0002](../adr/0002-mcp-proceso-aparte-unico-escritor.md)).

| Antes | Ahora |
|---|---|
| `albumes` (`id`, `titulo`, `anio`, `sello`, `estudio_o_sesion`, `resumen_documental`, `pistas`, `portada_url`, `mbid`, `fuente_url`, `fuente_licencia`) | `albums` (`id`, `title`, `year`, `label`, `studio_or_session`, `documentary_summary`, `tracks`, `cover_url`, `mbid`, `source_url`, `source_license`) |
| `musicos` (`id`, `nombre`, `instrumento_principal`, `pais`, `mbid`) | `musicians` (`id`, `name`, `main_instrument`, `country`, `mbid`) |
| `album_musicos` (`album_id`, `musico_id`, `rol` [`lider`\|`sideman`\|`productor`], `instrumento`, `sesion_fecha`) | `album_musicians` (`album_id`, `musician_id`, `role` [`leader`\|`sideman`\|`producer`], `instrument`, `session_date`) |
| `estilos` (`id`, `nombre`, `familia` [`jazz`\|`blues`\|`puente`], `descripcion`) | `styles` (`id`, `name`, `family` [`jazz`\|`blues`\|`bridge`], `description`) |
| `album_estilos` (`album_id`, `estilo_id`, `es_principal`) | `album_styles` (`album_id`, `style_id`, `is_main`) |
| `album_relaciones` (`id`, `album_origen_id`, `album_destino_id`, `tipo` [`influencia`\|`puente_estilistico`\|`misma_escena`\|`respuesta_musical`], `explicacion_documental`, `fuente_url`) | `album_relations` (`id`, `source_album_id`, `target_album_id`, `type` [`influence`\|`stylistic_bridge`\|`same_scene`\|`musical_response`], `documentary_explanation`, `source_url`) |
| `oyentes` (`id`, `nombre`, `nivel` [`principiante`\|`intermedio`], `creado_en`) | `listeners` (`id`, `display_name`, `level` [`beginner`\|`intermediate`], `created_at`) |
| `biblioteca_personal` (`oyente_id`, `album_id`, `propuesta_id`, `nota_oyente`, `agregado_en`) | `personal_library` (`listener_id`, `album_id`, `proposal_id`, `listener_note`, `added_at`) |
| `propuestas` (`id`, `oyente_id`, `tipo_operacion`, `estado`, `payload_propuesto`, `valor_actual`, `valor_propuesto`, `json_patch`, `resumen_humano`, `creado_en`, `resuelto_en`, `revisado_por`) | `proposals` (`id`, `listener_id`, `operation_type`, `status`, `proposed_payload`, `current_value`, `proposed_value`, `json_patch`, `human_summary`, `created_at`, `resolved_at`, `reviewed_by`, **(nueva)** `trace_id UUID`, **(nueva)** `skill`, **(nueva)** `skill_version`, **(nueva)** `selected_ids TEXT[]`) |
| `auditoria` (`id`, `trace_id`, `timestamp`, `oyente_id`, `evento`, `skill_cargada`, `mcp_tool`, `propuesta_id`, `revisado_por`, `detalle`) | `audit_log` (`id`, `trace_id`, `ts`, `listener_id`, `stage`, `skill`, `mcp_tool`, `proposal_id`, `reviewed_by`, `detail`) |

Los estados de la Propuesta ya estaban en inglés y no cambian: `AWAITING_HUMAN_APPROVAL`, `APPROVED`, `COMMITTED`, `CANCELLED_BY_HUMAN`.

Los candidatos que devuelve la consulta KAG pasan a tener estos campos: `{album_id, hop, connection_type, evidence_path, detail, source_url}`. La consulta la expone el MCP como el Resource `bluejourney://album/{album_id}/candidates`, y el grafo agrupa esas filas por álbum antes de pasarlas al LLM (ver [§11](skills-y-mcp.md#11-skills-router-y-mcp-resources)).

En `album_musicians`:

- hay una fila por músico y rol. Si toca más de un instrumento, van juntos en `instrument` («voz y guitarra»); quien produce lleva `producción`;
- `session_date` es texto y guarda la primera sesión con la precisión que da MusicBrainz: `1957-09-15`, `1963-09` o `1965`. Nunca se completa con un día inventado.

`proposals.operation_type` vale `add_to_library` o `remove_from_library`, el nombre de la skill que creó la Propuesta.

### Permisos por rol

Es lo que otorga `db/init/30-grants.sql`. Reemplaza a la matriz de [Definir el modelo de datos y el Catálogo semilla](https://github.com/Nicolas725/blue-journey-utn/issues/7).

| Tablas | `bj_mcp` | `bj_api` |
|---|---|---|
| Catálogo semilla (`albums`, `musicians`, `album_musicians`, `styles`, `album_styles`, `album_relations`) y `listeners` | `SELECT` | `SELECT` |
| `personal_library` | `SELECT`, `INSERT`, `UPDATE`, `DELETE` | `SELECT` |
| `proposals` | `SELECT`, `INSERT`, `UPDATE` | `SELECT` |
| `audit_log` | `SELECT`, `INSERT` | `SELECT` |
| Schema `langgraph` (checkpoints) | ninguno | todos: crea y administra sus tablas |

- **`bj_admin`** es el dueño de la base: crea el esquema y corre el seed. Ni la API ni el MCP se conectan con ese rol.
- **`DELETE`** existe solo sobre `personal_library`, para `confirm_remove_from_library`.
- **`audit_log` solo crece:** la aplicación puede agregar registros, no modificarlos ni borrarlos.

### Fuentes de los datos del Catálogo semilla

| Dato | Fuente | Qué respalda el enlace |
|---|---|---|
| Datos del álbum y créditos | MusicBrainz | `albums.source_url` lleva al disco en MusicBrainz. |
| Resumen (`documentary_summary`) | Artículos de Wikipedia en inglés, a partir de los que un agente de IA lo redactó en español | No tiene enlace propio. El de MusicBrainz respalda los datos del disco, no el resumen. |
| Relaciones entre discos (`album_relations`) | Wikipedia (19) y Guitar Player (1) | `album_relations.source_url` lleva al artículo. MusicBrainz no documenta influencias, escenas ni respuestas musicales. |
| Estilos (`album_styles`) | Clasificación de Blue Journey: los asignó el equipo | Ninguno. En una conexión por estilo, el enlace lleva al disco y no respalda el estilo ([§11](skills-y-mcp.md#11-skills-router-y-mcp-resources)). |

- **Fuentes aceptadas para las relaciones.** Wikipedia y Guitar Player ([decisión](https://github.com/Nicolas725/blue-journey-utn/issues/51)). Se conservan las dos relaciones cuya fuente conecta a los artistas y no a los discos: *Midnight Blue* → *Folk Singer* e *Idle Moments* → *A Love Supreme*. Su explicación dice solo lo que dice la fuente.
- **Licencia.** `source_license` (`CC0-1.0`) vale para los datos de los álbumes, no para las relaciones.

## 2. Oyentes y Selector de Oyente

- **Oyentes del seed.** El seed carga 4 Oyentes fijos en `listeners`: `juan-manuel`, `lucas`, `nicolas` y `ariel`, cada uno con su `display_name`. Reemplazan a `oyente-demo`.
- **Biblioteca inicial.** Los 4 arrancan con la misma Biblioteca personal: `kind-of-blue-1959` y `folk-singer-1964`. El seed se la da solo a los Oyentes que crea esa corrida: repetirlo actualiza el Catálogo semilla y no cambia la Biblioteca personal de nadie.
- **No es autenticación.** No hay contraseña. El Selector de Oyente solo dice a nombre de quién se pide, se aprueba y se guarda cada cambio. Cambiar de Oyente no modifica datos, así que no es un Botón ciego. El alcance del freno HITL en un prototipo sin autenticación está en [§6](aprobacion-y-patch.md#hasta-dónde-llega-el-freno).
- **Header en cada pedido.** El front manda el Oyente elegido en el header `X-Listener-Id` en **todos** los pedidos a `/api/*` y `/cowork/*`. Las excepciones son `GET /api/listeners` y `GET /api/agent-status`, que se piden antes de elegir y no dependen del Oyente.
  - Si el header falta o el Oyente no existe: `400`.
  - El día que haya un login de verdad, solo cambia de dónde sale el header.
- **Aislamiento.** Cada Oyente ve y modifica solo su propia Biblioteca personal.
- **Propuestas pendientes.** Si se cambia de Oyente con una Propuesta pendiente, la UI descarta la tarjeta y la Propuesta queda en `AWAITING_HUMAN_APPROVAL`. Solo su dueño puede resolverla.

## 8. Ids y propagación

| Id | Quién lo genera | Dónde viaja |
|---|---|---|
| `trace_id` (UUID v4) | FastAPI, uno por pedido a `/cowork/intent` | En todas las respuestas, en todo `log_event` y en `proposals.trace_id`. En `/cowork/approve` se reutiliza el de la Propuesta. |
| `proposal_id` (`^HITL-[0-9A-F]{8}$`) | FastAPI, antes de invocar el grafo | Es el `thread_id` de LangGraph; se pasa a `propose_add_to_library`. |

Una vuelta de `recommend_albums` no crea ninguna Propuesta ni se reanuda: su `thread_id` es el `trace_id`.

La Propuesta guarda `trace_id`, `skill`, `skill_version` y `selected_ids`. Así, la aprobación, que llega en otro pedido HTTP, puede reconstruir la cadena **Selección Humana → Skill cargada → MCP Tool → Aprobación HITL → Estado persistido** que pide la consigna, y puede verificar que el cambio no se salga de lo que el Oyente seleccionó.

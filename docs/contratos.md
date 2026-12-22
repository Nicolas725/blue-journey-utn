# Contratos de Blue Journey (Entrega 2)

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

Renombra el modelo de [Definir el modelo de datos y el Catálogo semilla](https://github.com/Nicolas725/blue-journey-utn/issues/7). Las columnas marcadas como **(nueva)** las agrega este ticket. Los roles `bj_admin`, `bj_mcp` y `bj_api`, los permisos y los slugs `TEXT` quedan igual.

El contenedor `api` recibe `DATABASE_URL_ADMIN` (`bj_admin`) porque ahí se corre el seed (`docker compose exec api uv run python -m app.seed`), y `app/seed.py` es el único código que la lee. La API y el agente se conectan siempre con `DATABASE_URL_API` (`bj_api`), que no puede escribir datos del dominio ([ADR 0002](adr/0002-mcp-proceso-aparte-unico-escritor.md)).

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

Los candidatos que devuelve la consulta KAG pasan a tener estos campos: `{album_id, hop, connection_type, evidence_path, detail, source_url}`. La consulta la expone el MCP como el Resource `bluejourney://album/{album_id}/candidates`, y el grafo agrupa esas filas por álbum antes de pasarlas al LLM (ver §11).

En `album_musicians`:

- hay una fila por músico y rol. Si toca más de un instrumento, van juntos en `instrument` («voz y guitarra»); quien produce lleva `producción`;
- `session_date` es texto y guarda la primera sesión con la precisión que da MusicBrainz: `1957-09-15`, `1963-09` o `1965`. Nunca se completa con un día inventado.

`proposals.operation_type` vale `add_to_library` o `remove_from_library`, el nombre de la skill que creó la Propuesta.

## 2. Oyentes y Selector de Oyente

- **Oyentes del seed.** El seed carga 4 Oyentes fijos en `listeners`: `juan-manuel`, `lucas`, `nicolas` y `ariel`, cada uno con su `display_name`. Reemplazan a `oyente-demo`.
- **Biblioteca inicial.** Los 4 arrancan con la misma Biblioteca personal: `kind-of-blue-1959` y `folk-singer-1964`. El seed se la da solo a los Oyentes que crea esa corrida: repetirlo actualiza el Catálogo semilla y no cambia la Biblioteca personal de nadie.
- **No es autenticación.** No hay contraseña. El Selector de Oyente solo dice a nombre de quién se pide, se aprueba y se guarda cada cambio. Cambiar de Oyente no modifica datos, así que no es un Botón ciego.
- **Header en cada pedido.** El front manda el Oyente elegido en el header `X-Listener-Id` en **todos** los pedidos a `/api/*` y `/cowork/*`. Las excepciones son `GET /api/listeners` y `GET /api/agent-status`, que se piden antes de elegir y no dependen del Oyente.
  - Si el header falta o el Oyente no existe: `400`.
  - El día que haya un login de verdad, solo cambia de dónde sale el header.
- **Aislamiento.** Cada Oyente ve y modifica solo su propia Biblioteca personal.
- **Propuestas pendientes.** Si se cambia de Oyente con una Propuesta pendiente, la UI descarta la tarjeta y la Propuesta queda en `AWAITING_HUMAN_APPROVAL`. Solo su dueño puede resolverla.

## 3. Endpoints

| Método y ruta | Header | Con el MCP apagado |
|---|---|---|
| `GET /api/listeners` | no | funciona |
| `GET /api/library` | `X-Listener-Id` | funciona |
| `GET /api/albums`, `GET /api/albums/{album_id}` | `X-Listener-Id` | funciona |
| `GET /api/agent-status` | no | funciona (responde `mcp_enabled: false`) |
| `POST /cowork/intent` | `X-Listener-Id` | `503 mcp_disabled` |
| `POST /cowork/approve` | `X-Listener-Id` | `503 mcp_disabled` |

No hay `GET /cowork/state`. El estado compartido es `GET /api/library`.

`api` y `mcp` exponen además `GET /health`, fuera de `/api/*`. Responde `200` con `{"status": "ok"}` cuando el proceso está listo. Con `MCP_ENABLED=false`, el de `mcp` responde `503` con `{"status": "disabled"}`. Es operativo (Docker Compose y los scripts de prueba); la webapp no lo usa.

Las tres lecturas nuevas (`albums`, `albums/{album_id}` y `agent-status`) las define [Definir cómo se ve la webapp](https://github.com/Nicolas725/blue-journey-utn/issues/13). Son de solo lectura: no pasan por el agente ni modifican nada, así que no son Botones ciegos.

### `GET /api/listeners`

```json
{ "listeners": [ { "id": "ariel", "display_name": "Ariel" }, { "id": "juan-manuel", "display_name": "Juan Manuel" } ] }
```

### `GET /api/library`: el documento sobre el que se calcula el JSON Patch

Es un mapa indexado por `album_id`, para que los `path` del patch sean estables. Con una lista, los índices se corren al agregar o quitar.

```json
{
  "library": {
    "kind-of-blue-1959": { "title": "Kind of Blue", "artist": "Miles Davis", "added_at": "2026-12-20T10:00:00Z", "proposal_id": null },
    "folk-singer-1964":  { "title": "Folk Singer", "artist": "Muddy Waters", "added_at": "2026-12-20T10:00:00Z", "proposal_id": null }
  }
}
```

- `artist` sale de los `album_musicians` con `role = 'leader'`, unidos con " & ".
- `proposal_id` es `null` solo para los discos que precarga el seed.
- El orden es el de alta. Los que se agregaron juntos van por `album_id`, como en su JSON Patch: aplicar el patch de `COMMITTED` al documento anterior da el posterior, también en el orden.

### `GET /api/albums`: el Catálogo semilla para las vistas

Devuelve los 20 álbumes en una lista, ordenada por `family` (`jazz`, `bridge`, `blues`), después por `year` y, en el mismo año, por `title`. `in_personal_library` depende del Oyente del header.

```json
{
  "albums": [
    { "id": "kind-of-blue-1959", "title": "Kind of Blue", "artist": "Miles Davis", "year": 1959, "label": "Columbia",
      "family": "jazz", "styles": ["Jazz modal"], "in_personal_library": true }
  ]
}
```

- `artist` se arma igual que en `GET /api/library`.
- `family` es la `family` del estilo con `is_main = true`.
- `styles` son los `name` de `album_styles`, con el principal primero.
- No se expone `cover_url`. La webapp dibuja la tapa: un degradé según `family`, con las iniciales del título. Así no hay llamadas externas en tiempo de ejecución ni tapas con derechos de autor en el repo.

### `GET /api/albums/{album_id}`: la ficha

Tiene los mismos campos que un elemento de la lista, más el resumen y los músicos. Si el álbum no existe: `404 unknown_album`.

```json
{
  "id": "kind-of-blue-1959", "title": "Kind of Blue", "artist": "Miles Davis", "year": 1959, "label": "Columbia",
  "family": "jazz", "styles": ["Jazz modal"], "in_personal_library": true,
  "summary": "Sesiones de 1959 que llevaron el jazz modal al gran público.",
  "musicians": [ { "name": "Miles Davis", "role": "leader", "instrument": "trompeta" },
                 { "name": "John Coltrane", "role": "sideman", "instrument": "saxo tenor" } ],
  "source_url": "https://musicbrainz.org/release-group/…"
}
```

`musicians` va ordenado por `role` (`leader`, `sideman`, `producer`) y, dentro de cada rol, por `name`. Quien cumple dos roles aparece una vez por cada uno.

`summary` es `albums.documentary_summary`. Los valores que lee el Oyente (`styles`, `summary`, `instrument`) van en español, como sale del seed. Los que son identificadores (`family`, `role`) van en inglés.

### `GET /api/agent-status`: el indicador del agente

```json
{ "mcp_enabled": true }
```

- FastAPI consulta el `/health` del MCP con un timeout de 1 s, con el mismo chequeo que hace antes de `/cowork/*`. Si no responde `200`, `mcp_enabled` es `false`.
- La webapp lo pide al cargar, cada 10 s y después de cada `503 mcp_disabled`. Con esa respuesta muestra "Agente encendido" o "Agente apagado · solo lectura". Si la API no contesta, también muestra "Agente apagado · solo lectura".
- Es solo un indicador. Los botones de la webapp **no** se deshabilitan con el MCP apagado: se pueden tocar, `/cowork/*` responde `503 mcp_disabled` y la webapp muestra el mensaje. Así la Prueba 1 también se ve en pantalla.

## 4. `POST /cowork/intent`

### Pedido: `IntentRequest`

Son los 4 campos que fija la consigna. La identidad del Oyente viaja en el header, no en el cuerpo.

```json
{
  "selected_ids": ["kind-of-blue-1959"],
  "current_view": "album_detail",
  "human_intent": "recomendame discos parecidos a este",
  "constraints": { "max_recommendations": 3 }
}
```

| Campo | Tipo y regla |
|---|---|
| `selected_ids` | `list[str]`: entre 1 y 5 slugs de `albums.id`, sin repetir |
| `current_view` | `Literal["catalog", "album_detail", "personal_library", "recommendations"]` |
| `human_intent` | `str`: obligatorio, entre 1 y 500 caracteres, con espacios recortados. Es el pedido del Oyente en sus palabras: el router lo usa para elegir la skill, el LLM para redactar y la auditoría lo guarda. |
| `constraints` | `Constraints`: `{ "max_recommendations": int 1..5 = 5 }` |

Los 4 campos son obligatorios. Dentro de `constraints`, `max_recommendations` se puede omitir y vale 5.

**Orden de los chequeos.** Cada pedido genera su `trace_id` y pasa por: MCP encendido (`503 mcp_disabled`), Oyente (`400 unknown_listener`), forma del pedido (`422`), álbumes (`404 unknown_album`) y router (§11). `INTENT_RECEIVED` se registra cuando el pedido ya es válido, antes de buscar los álbumes: un `404 unknown_album` también deja traza. La única excepción al orden es un cuerpo que no es JSON: responde `422` antes que nada, también con el MCP apagado.

`selected_ids` dice **sobre qué** se actúa y `human_intent` dice **qué** se quiere hacer. Una Propuesta nunca toca álbumes que no estén en `selected_ids`, diga lo que diga el texto.

### Respuesta: `IntentResponse`

Es una unión discriminada por `response_type`, siempre con `200`. Todas las variantes llevan `trace_id`.

#### `response_type: "recommendations"`

```json
{
  "response_type": "recommendations",
  "trace_id": "6f1c…",
  "skill": "recommend_albums",
  "recommendations": [
    {
      "album_id": "a-love-supreme-1965",
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "explanation": "Coltrane tocó el saxo tenor en Kind of Blue; …",
      "evidence": [
        { "connection_type": "shared_musician", "evidence_path": ["kind-of-blue-1959", "john-coltrane", "a-love-supreme-1965"], "detail": "John Coltrane: saxo tenor en Kind of Blue; voz y saxo tenor en A Love Supreme", "source_url": "https://musicbrainz.org/…" }
      ]
    }
  ]
}
```

`evidence` trae **todos** los caminos que unen el disco con la selección, con la forma del §11: los primeros cubren a cada álbum seleccionado con su conexión más fuerte.

Una Recomendación no modifica datos, así que se responde con una lista y no con un JSON Patch.

#### `response_type: "proposal"`

Usa la forma del docente, `ui_component` + `proposal`, dentro del mismo sobre.

```json
{
  "response_type": "proposal",
  "trace_id": "6f1c…",
  "skill": "add_to_library",
  "ui_component": "HITL_DIFF_CARD",
  "proposal": {
    "proposal_id": "HITL-8F3A19C2",
    "status": "AWAITING_HUMAN_APPROVAL",
    "human_summary": "Agregar A Love Supreme a tu Biblioteca personal.",
    "diffs": [
      {
        "id": "a-love-supreme-1965",
        "field": "in_personal_library",
        "current_value": false,
        "proposed_value": true,
        "album": { "title": "A Love Supreme", "artist": "John Coltrane" }
      }
    ],
    "json_patch": [
      { "op": "add", "path": "/library/a-love-supreme-1965", "value": { "title": "A Love Supreme", "artist": "John Coltrane", "added_at": null, "proposal_id": "HITL-8F3A19C2" } }
    ]
  }
}
```

- **`diffs`** tiene una fila por cada álbum que se agrega, y es lo que lee el Oyente.
- **`json_patch`** es lo que se aplica. La tarjeta lo muestra plegado como "detalle técnico", para que se vea que el patch aprobado y el aplicado son el mismo.
- El orden de `diffs` es el que eligió el modelo. El de `json_patch` es por `path`, así el mismo cambio da siempre el mismo patch.
- **`added_at`** va en `null` en la Propuesta. Lo completa el `confirm`, y el patch de `COMMITTED` lo trae con el valor real (ver §6).
- **En la base:**
  - `proposals.current_value` y `proposals.proposed_value` guardan la lista de `album_id` de la Biblioteca personal antes y después.
  - `proposals.proposed_payload` guarda los `album_id` que se agregan.

**Propuesta de quitar** (`skill: "remove_from_library"`). Tiene la misma forma, con el diff invertido y un patch `remove`:

```json
"diffs": [
  { "id": "folk-singer-1964", "field": "in_personal_library", "current_value": true, "proposed_value": false,
    "album": { "title": "Folk Singer", "artist": "Muddy Waters" } }
],
"json_patch": [ { "op": "remove", "path": "/library/folk-singer-1964" } ]
```

El patch `remove` no tiene `value`, así que es idéntico en la Propuesta y en `COMMITTED`. `proposals.proposed_payload` guarda los `album_id` que se quitan.

#### `response_type: "abstention"`

```json
{ "response_type": "abstention", "trace_id": "6f1c…", "skill": "recommend_albums", "reason": "no_candidates", "message": "No encontré en el Catálogo semilla discos con evidencia que los conecte con tu selección." }
```

Valores de `reason`:

| `reason` | Cuándo |
|---|---|
| `no_candidates` | La consulta KAG no devolvió candidatos. Es una compuerta antes del LLM. |
| `already_in_library` | `add_to_library`: todos los `selected_ids` ya están en la Biblioteca personal. Es una compuerta antes del LLM. |
| `not_in_library` | `remove_from_library`: ninguno de los `selected_ids` está en la Biblioteca personal. Es una compuerta antes del LLM. |
| `llm_abstained` | El LLM declaró `abstention` con un motivo. Ese motivo es el `message`. |
| `validation_failed` | El validador falló dos veces. |

Una Abstención nunca crea una Propuesta ni modifica nada. El `message` va en español, porque lo lee el Oyente.

#### `response_type: "no_skill"`

```json
{ "response_type": "no_skill", "trace_id": "6f1c…", "cause": "ambiguous", "message": "No me queda claro qué querés hacer. Probá con «recomendame…», «agregá…» o «quitá…»." }
```

`cause` vale `"none"` si no coincidió ninguna regla del router, o `"ambiguous"` si coincidieron dos. En los dos casos no se carga ninguna skill ni se llama al LLM.

## 5. Salida estructurada del LLM

Hay una llamada por vuelta, con salida Pydantic. El LLM **nunca escribe evidencia, `source_url` ni ids nuevos**: el código los agrega a partir de los candidatos de la consulta KAG o de `selected_ids`.

```python
class Abstention(BaseModel):
    reason: str                      # motivo en español, para el Oyente

class RecommendationPick(BaseModel):
    album_id: str                    # debe estar entre los candidatos KAG
    explanation: str

class RecommendOutput(BaseModel):    # skill recommend_albums, T=0.3
    abstention: Abstention | None
    recommendations: list[RecommendationPick]   # entre 1 y max_recommendations

class AddToLibraryOutput(BaseModel): # skill add_to_library, T=0
    abstention: Abstention | None
    album_ids: list[str]             # subconjunto de selected_ids que no está en la Biblioteca
    human_summary: str

class RemoveFromLibraryOutput(BaseModel): # skill remove_from_library, T=0
    abstention: Abstention | None
    album_ids: list[str]             # subconjunto de selected_ids que sí está en la Biblioteca
    human_summary: str
```

Los textos que lee el Oyente (`explanation`, `human_summary`, `Abstention.reason`) van siempre en español rioplatense, con voseo, aunque `human_intent` venga en otro idioma. Cada `SKILL.md` lo pide de forma explícita.

El validador determinístico ([ADR 0003](adr/0003-agente-una-llamada-estructurada-router-por-reglas.md)) es el mismo para las tres skills. Controla que:

- la salida se pueda leer como el modelo Pydantic de la skill, sin campos de más;
- venga exactamente uno entre `abstention` y los álbumes elegidos;
- los `album_id` no se repitan y estén entre los válidos de la skill: los candidatos, o los `selected_ids` que indica el comentario de cada modelo;
- en `recommend_albums`, no haya más de `max_recommendations`;
- los textos para el Oyente (`explanation`, `human_summary`, `Abstention.reason`) no estén vacíos, y `explanation` no pase los 400 caracteres.

Si falla, registra `VALIDATION_FAILED` y pide una corrección: el mismo pedido con un campo más, `correction: {rejected_answer, error}`. `rejected_answer` es lo que contestó el modelo, tal cual, y `error` junta todo lo que estuvo mal, en inglés como las `SKILL.md`. Si la corrección también falla, responde con una Abstención `validation_failed`. Nunca hay más de 2 respuestas del modelo por vuelta.

## 6. `POST /cowork/approve`

### Pedido: `ApprovalRequest`

```json
{ "proposal_id": "HITL-8F3A19C2", "approved": true, "reviewed_by": "ariel" }
```

`reviewed_by` tiene que coincidir con el header `X-Listener-Id` y con el `listener_id` de la Propuesta. Si no coincide: `403 forbidden_listener`. `approved` tiene que ser un booleano: un texto como `"true"` responde `422`.

**Orden de los chequeos.** MCP encendido (`503 mcp_disabled`), Oyente (`400 unknown_listener`), forma del pedido (`422`), Propuesta (`404 unknown_proposal`), dueño (`403 forbidden_listener`) y estado (`409 proposal_already_resolved`). La Tool vuelve a controlar los tres últimos con la fila bloqueada, así que de dos decisiones simultáneas gana una sola. Los errores posteriores al `404` llevan el `trace_id` de la Propuesta.

### Respuesta: `ApprovalResponse`

```json
{ "status": "COMMITTED", "proposal_id": "HITL-8F3A19C2", "trace_id": "6f1c…",
  "json_patch": [ { "op": "add", "path": "/library/a-love-supreme-1965", "value": { "title": "A Love Supreme", "artist": "John Coltrane", "added_at": "2026-12-21T15:02:11Z", "proposal_id": "HITL-8F3A19C2" } } ] }
```

```json
{ "status": "CANCELLED_BY_HUMAN", "proposal_id": "HITL-8F3A19C2", "trace_id": "6f1c…" }
```

El `trace_id` es el de la Propuesta, así que las dos vueltas quedan unidas en una sola traza.

### Transiciones

Todas las hace el MCP, que es el único escritor ([ADR 0002](adr/0002-mcp-proceso-aparte-unico-escritor.md)).

- **Aprobar.** `confirm_add_to_library` hace, en **una sola transacción**: `AWAITING_HUMAN_APPROVAL → APPROVED`, el `INSERT` en `personal_library` y `→ COMMITTED`. `APPROVED` queda como evento de auditoría (`HITL_APPROVED`), nunca como estado final.
  - Antes de escribir, verifica que el patch solo traiga operaciones `add` sobre álbumes de `proposals.selected_ids`. Si no, rollback y `409 patch_conflict`.
  - Si el patch choca con el estado actual porque alguno de los álbumes ya está, hace rollback, la Propuesta sigue en `AWAITING_HUMAN_APPROVAL` y responde `409 patch_conflict`. Lo decide la escritura misma, por la cantidad de filas que cambió: en RFC 6902, un `add` sobre una clave que ya existe la reemplaza, no falla. Así, de dos Propuestas distintas con el mismo álbum aprobadas a la vez también entra una sola.
  - Si la Propuesta ya no estaba en `AWAITING_HUMAN_APPROVAL` (el `UPDATE … WHERE status = …` no cambió ninguna fila): `409 proposal_already_resolved`.
- **Quitar.** `confirm_remove_from_library` sigue los mismos pasos, con un `DELETE` en `personal_library` en lugar del `INSERT`. El patch solo puede traer operaciones `remove`. Si alguno de los álbumes ya no está en la Biblioteca, el `DELETE` borra menos filas que las del patch y responde `409 patch_conflict`.
- **Qué Tool se llama.** `/cowork/approve` elige la Tool de confirmación según `proposals.operation_type`: `confirm_add_to_library` o `confirm_remove_from_library`.
- **Cancelar.** `cancel_proposal` pasa la Propuesta a `CANCELLED_BY_HUMAN` sin tocar la Biblioteca personal. Sirve para los dos tipos de Propuesta.

### Cuando no se sabe si la decisión se aplicó

Si el MCP se cae o pasa los 5 s después de recibir la Tool, pudo haber guardado el cambio sin que la API se entere.

- **Qué recibe el Oyente.** `503 mcp_disabled`, con un `message` que no afirma ninguna de las dos cosas: «El agente dejó de contestar y no sabemos si tu decisión llegó a aplicarse…». Si el MCP ya estaba apagado, o rechazó la Tool por estarlo, no se guardó nada y el `message` es el de siempre.
- **Cómo se sale.** Volviendo a decidir, con la misma respuesta o con la otra. Si la primera se había guardado, la Tool contesta `409 proposal_already_resolved`: no se aplica dos veces, y la webapp vuelve a leer la Biblioteca personal. Si no, vale la decisión nueva. Si la primera sigue en curso, la segunda espera a que suelte la fila.
- **Por qué no se contesta `COMMITTED` al reintentar.** Una segunda aprobación recibe siempre `409`: así, «dos aprobaciones, un solo cambio» vale también para los reintentos. La API tampoco lee el estado de la Propuesta por su cuenta, porque una Tool demorada puede guardar justo después.

### El freno en el grafo

- **Pausa.** `propose_change` guarda la Propuesta y el nodo siguiente, `human_gate`, solo llama a `interrupt()` con la tarjeta `HITL_DIFF_CARD`. LangGraph vuelve a ejecutar entero el nodo que se pausó, así que ahí no puede haber nada más.
- **Reanudación.** `/cowork/approve` reanuda el hilo `proposal_id` con `Command(resume=…)`, y `resolve_proposal` llama a la Tool. La decisión que se aplica es siempre la del pedido actual: si un intento anterior falló después del freno, el Oyente puede volver con otra.
- **La fuente de verdad es `proposals`, no el checkpoint.** Si el checkpoint falta o quedó en otro punto, la decisión se aplica igual, con la misma Tool y los mismos controles. La respuesta es siempre la de la Tool a ese pedido, nunca el resultado que haya dejado en el grafo otra decisión simultánea.
- **Qué Tool puede llamar.** El código controla que esté en `allowed_mcp_tools` de la skill que creó la Propuesta, también si después se la deshabilitó. Si no está, es un error de la `SKILL.md`: `500`, sin llamar a la Tool.
- **Una Propuesta que el Oyente no llegó a ver.** Si el MCP la guarda pero se cae antes de contestar, la respuesta es `503 mcp_disabled`. La fila queda en `AWAITING_HUMAN_APPROVAL`: nadie recibió su `proposal_id` y la Biblioteca personal no cambió.

## 7. JSON Patch

JSON Patch es el estándar [RFC 6902](https://datatracker.ietf.org/doc/html/rfc6902): describe un cambio sobre un documento JSON como una lista de operaciones (`add`, `remove`, `replace`, `move`, `copy`, `test`) con un `path` dentro del documento.

En Blue Journey se usa así:

1. **Lo exige la consigna**: la UI recibe deltas (JSON Patch) y la respuesta `COMMITTED` trae `json_patch`.
2. **Se calcula una sola vez**, en la fase 1, con `jsonpatch.make_patch` sobre el documento `{"library": …}` de `GET /api/library`, y se guarda en `proposals.json_patch`. Es el mismo patch que se muestra en la tarjeta, el que se aplica en `confirm` y el que vuelve en `COMMITTED`. La única diferencia es `added_at`, que pasa de `null` al momento real de la escritura. La fila de `proposals` conserva el patch como lo vio el Oyente; el que lleva la fecha es el de `COMMITTED` y el de la auditoría.
3. **React lo aplica** sobre la Biblioteca personal que tiene en memoria, con `fast-json-patch` o similar, sin recargar.
4. **Queda en la auditoría**, en `detail.json_patch` de la línea `MCP_TOOL_COMMITTED`.

En los `path`, los slugs con `~` o `/` se escapan como `~0` y `~1`. Los slugs actuales no los usan.

## 8. Ids y propagación

| Id | Quién lo genera | Dónde viaja |
|---|---|---|
| `trace_id` (UUID v4) | FastAPI, uno por pedido a `/cowork/intent` | En todas las respuestas, en todo `log_event` y en `proposals.trace_id`. En `/cowork/approve` se reutiliza el de la Propuesta. |
| `proposal_id` (`^HITL-[0-9A-F]{8}$`) | FastAPI, antes de invocar el grafo | Es el `thread_id` de LangGraph; se pasa a `propose_add_to_library`. |

Una vuelta de `recommend_albums` no crea ninguna Propuesta ni se reanuda: su `thread_id` es el `trace_id`.

La Propuesta guarda `trace_id`, `skill`, `skill_version` y `selected_ids`. Así, la aprobación, que llega en otro pedido HTTP, puede reconstruir la cadena **Selección Humana → Skill cargada → MCP Tool → Aprobación HITL → Estado persistido** que pide la consigna, y puede verificar que el cambio no se salga de lo que el Oyente seleccionó.

## 9. Errores

Todos los errores siguen la forma de `HTTPException` de FastAPI:

```json
{ "detail": { "reason": "mcp_disabled", "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.", "trace_id": "6f1c…" } }
```

| Código | `reason` | Cuándo |
|---|---|---|
| `400` | `unknown_listener` | Falta `X-Listener-Id` o el Oyente no existe. |
| `404` | `unknown_album` | `GET /api/albums/{album_id}` con un id que no está en el Catálogo semilla, o `POST /cowork/intent` con alguno así en `selected_ids`. En ese caso se responde antes del router. |
| `403` | `forbidden_listener` | `reviewed_by` no coincide con el header o con el dueño de la Propuesta. |
| `404` | `unknown_proposal` | `POST /cowork/approve` con un `proposal_id` que no existe. |
| `409` | `proposal_already_resolved` | La Propuesta ya no estaba pendiente. |
| `409` | `patch_conflict` | El patch no aplica sobre el estado actual, o toca álbumes fuera de `selected_ids`. También en `/cowork/intent`, si la Biblioteca personal cambió mientras el modelo contestaba y la Propuesta ya no se puede crear. |
| `422` | (de FastAPI) | El pedido no cumple el contrato. |
| `503` | `mcp_disabled` | `/health` del MCP no responde o el MCP está apagado. Se chequea antes del LLM y de la base. También si el MCP se cae, se cuelga (5 s por llamada) o se apaga en medio de la vuelta. En `/cowork/approve`, eso no asegura que no se haya aplicado (§6). |
| `503` | `llm_unavailable` | Se agotó la `FALLBACK_CHAIN`, o un proveedor rechazó el pedido por un error de configuración (abajo). |
| `503` | `time_limit` | La vuelta pasó los 60 s (`TURN_TIMEOUT_SECONDS`). |

`trace_id` puede ser `null` si el error ocurre antes de generarlo, por ejemplo en un `400`.

### Cuándo se rota de proveedor

El cliente LLM recorre la `FALLBACK_CHAIN` en orden, sin reintentar con el mismo proveedor. Cada llamada LLM de la vuelta (la inicial y la corrección) empieza por el primero.

| Qué pasó | `cause` | Qué hace |
|---|---|---|
| `429`, o `413` (Groq lo usa si un solo pedido pasa los tokens por minuto de la cuenta) | `rate_limit` | rota |
| Más de 20 s (`LLM_TIMEOUT_SECONDS`), o `408` | `timeout` | rota |
| No se pudo conectar | `connection` | rota |
| `5xx` | `server_error` | rota |
| `200` con un objeto `error` (arriba de todo o dentro de la opción, como puede hacer OpenRouter), sin opciones o que no es JSON | `error_in_body` | rota |
| `400`, `401`, `402` o cualquier otro `4xx` | `configuration` | **corta** |

- **Error de configuración** (clave inválida, sin saldo, modelo que no existe). No se rota: otro proveedor lo taparía y se repetiría en cada vuelta. El Oyente recibe el mismo `503 llm_unavailable` que con la cadena agotada, porque para él es lo mismo y no lo puede arreglar. La diferencia queda para quien opera: `LLM_UNAVAILABLE` con `reason: "configuration_error"` y una línea `ERROR` en el log del servidor con el proveedor y el status.
- **Proveedor sin clave.** No participa: se saltea sin llamarlo y no genera `LLM_FALLBACK`. Alcanza con configurar una clave, así que no es un error. Queda en `without_key` si la cadena se agota.
- **Nombre desconocido en `FALLBACK_CHAIN`, o un Hard Stop que no es un número positivo:** la API no arranca y dice cuál es.
- **Opciones por proveedor.** Todos reciben el mismo prompt, pero no aceptan lo mismo. `openrouter`, con su modelo `:free` por defecto, no garantiza un schema: se le pide `json_object` y la forma sale del ejemplo de la skill. Los demás reciben el JSON Schema estricto. `reasoning_effort` va en `low` para `groq` y `huggingface`, en `none` para `ollama`, y a `openrouter` no se le manda.

### Límite de tiempo de la vuelta

Los 60 s cuentan desde que el pedido es válido e incluyen todo: lecturas del MCP, las dos llamadas LLM y las rotaciones. Al vencerse se cancela lo que esté en curso, así que una respuesta tardía del modelo se descarta y no escribe nada. El límite deja de correr cuando la vuelta ya tiene su resultado y empieza a escribirlo: nunca se responde `time_limit` por un cambio que sí se guardó.

## 10. Auditoría: `log_event`, `audit_log` y `audit_trace.jsonl`

- **Fuente de verdad:** la tabla `audit_log`. FastAPI registra sus eventos con la Tool MCP `log_event` y además en el log del servidor, con `trace_id`.
- **Entrada de `log_event`:** `{trace_id, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail}`. `id` y `ts` los pone la base. Solo `trace_id` (UUID v4) y `stage` son obligatorios; `stage` es una de las etapas de abajo, salvo `MCP_DISABLED`, y no se aceptan otros campos.
- **Qué va en `detail`:** lo que no tiene columna propia, como `selected_ids`, `json_patch`, `skill_version`, `human_intent`, `cause`, `reason`, el proveedor LLM y el Hard Stop activado.
- **Exportación:** el script `export_audit_trace.py` vuelca `docs/pruebas/audit_trace.jsonl`, una línea por fila de la tabla entera, en orden cronológico, con los campos que no tienen dato en `null`. `skill_version`, `selected_ids` y `json_patch` salen de `detail`, que conserva el resto. `ts` va en UTC con microsegundos, para que se vea el orden de los eventos de una misma transacción. Corre solo, sin las pruebas, y pasa por el mismo `Output` que ellas:

```json
{"ts": "2026-12-21T15:02:11.482913Z", "trace_id": "6f1c…", "stage": "MCP_TOOL_COMMITTED", "listener_id": "ariel", "skill": "add_to_library", "skill_version": "1.0.0", "mcp_tool": "confirm_add_to_library", "proposal_id": "HITL-8F3A19C2", "selected_ids": ["a-love-supreme-1965"], "reviewed_by": "ariel", "json_patch": [{"op": "add", "path": "/library/a-love-supreme-1965", "value": {"…": "…"}}], "detail": {}}
```

### Etapas (`stage`)

| `stage` | Quién la registra | `detail` típico |
|---|---|---|
| `INTENT_RECEIVED` | FastAPI | `selected_ids`, `current_view`, `human_intent`, `constraints` |
| `ROUTER_NO_SKILL` | FastAPI | `cause`: `none` \| `ambiguous` |
| `SKILL_LOADED` | FastAPI | `skill_version` |
| `LLM_FALLBACK` | FastAPI | `failed_provider`, `next_provider`, `cause` y `status` (`null` si no hubo respuesta) |
| `LLM_UNAVAILABLE` | FastAPI | `reason`: `chain_exhausted` \| `configuration_error`; `attempts`: `provider`, `cause` y `status` de cada intento; `without_key`: los que no tenían clave |
| `VALIDATION_FAILED` | FastAPI | `attempt` (1 o 2), `error` |
| `HARD_STOP` | FastAPI | `limit`: `TURN_TIMEOUT_SECONDS`; `seconds` |
| `ABSTENTION` | FastAPI | `reason` |
| `RECOMMENDATIONS_DELIVERED` | FastAPI | `album_ids`: los recomendados |
| `HITL_PROPOSAL_CREATED` | MCP (`propose_add_to_library`, `propose_remove_from_library`) | `selected_ids`, `json_patch`, `skill_version` |
| `HITL_APPROVED` | MCP (`confirm_add_to_library`, `confirm_remove_from_library`) | — |
| `MCP_TOOL_COMMITTED` | MCP (`confirm_add_to_library`, `confirm_remove_from_library`) | `selected_ids`, `json_patch`, `skill_version` |
| `HITL_CANCELLED` | MCP (`cancel_proposal`) | — |
| `MCP_DISABLED` | solo el log del servidor | con el MCP apagado, `log_event` no está disponible |

La doble coincidencia del router (`ROUTER_NO_SKILL` con `cause: ambiguous`) va también a `audit_log`. Esto corrige lo que decía el [ADR 0003](adr/0003-agente-una-llamada-estructurada-router-por-reglas.md), que la mandaba solo al log del servidor.

## 11. Skills, router y MCP Resources

Resuelve [Definir las 2 SKILL.md y el AGENT_BOOTSTRAP.md](https://github.com/Nicolas725/blue-journey-utn/issues/12). Las skills viven en [`skills/<name>/SKILL.md`](../skills/), todas en inglés y con `enabled: true`:

| Skill | Resources | Tools | `requires_hitl` | T | Salida |
|---|---|---|---|---|---|
| `recommend_albums` | `album`, `album/{id}/candidates`, `library` | — | no | 0.3 | `RecommendOutput` |
| `add_to_library` | `album`, `library` | `propose_add_to_library`, `confirm_add_to_library`, `cancel_proposal` | sí | 0 | `AddToLibraryOutput` |
| `remove_from_library` | `album`, `library` | `propose_remove_from_library`, `confirm_remove_from_library`, `cancel_proposal` | sí | 0 | `RemoveFromLibraryOutput` |

`log_event` no figura en ninguna skill: es una Tool de infraestructura que usa FastAPI, no el agente.

### Frontmatter

`name`, `version` (semver; va a la auditoría como `skill_version`), `enabled`, `description`, `triggers: {views, keywords}`, `allowed_mcp_resources`, `allowed_mcp_tools`, `requires_hitl`, `temperature` y `output_model`.

- **`description`** es documentación para humanos y para el informe. El router **no** la lee. En Claude Code la `description` sirve para que un LLM elija la skill; acá el router es por reglas ([ADR 0003](adr/0003-agente-una-llamada-estructurada-router-por-reglas.md)), para no gastar una llamada LLM por vuelta y para que la Prueba 2 sea reproducible con cualquier proveedor. Si algún día el router pasa a ser un SLM (línea futura), puede usar `description` sin cambiar el formato.
- **`allowed_mcp_tools`** se controla en el código antes de cada Tool que modifica datos (§6). **`allowed_mcp_resources`** y **`requires_hitl`** documentan lo que el grafo ya hace: qué Resources lee para esa skill, y que toda Tool `propose_*` termina en `human_gate`. Cambiarlos en la `SKILL.md` no cambia el grafo.
- **El cuerpo** (todo lo que va después del frontmatter) es el prompt de sistema de la vuelta, con secciones fijas: *When to use*, *Preconditions*, *What you receive*, *Rules*, *Validation criteria* y *Example*. Lo que leen los humanos es lo mismo que lee el modelo.
- **Los Hard Stops** (2 llamadas, 20 s por proveedor, 60 s por vuelta, 1.500 tokens, 8 candidatos) son globales y viven en `.env`, no en cada skill.

### Router

1. FastAPI lee los frontmatters de todas las skills con `enabled: true` al arrancar. El cuerpo se carga recién cuando el router elige la skill.
2. `current_view` filtra las skills elegibles: las que tienen esa vista en `triggers.views`. Ninguna vista elige una skill por sí sola.
3. Se normaliza `human_intent` a minúsculas y sin tildes (`ñ` → `n`). Una palabra clave coincide si es el **comienzo de una palabra** del texto, o de una secuencia de palabras si tiene espacios. Por eso `sum` coincide con «sumá» pero no con «resumen».
4. Si coincide exactamente una skill elegible, se carga. Si no coincide ninguna, la respuesta es `no_skill` con `cause: none`; si coinciden dos o más, `no_skill` con `cause: ambiguous`.

| Vista | Skills elegibles |
|---|---|
| `catalog` | `recommend_albums`, `add_to_library` |
| `album_detail` | las tres |
| `personal_library` | `recommend_albums`, `remove_from_library` |
| `recommendations` | `recommend_albums`, `add_to_library` |

Las palabras clave están solo en español. Para la Entrega 2, todo lo que lee el Oyente va en español rioplatense; la UI en inglés queda fuera de alcance.

### Resource `bluejourney://album/{album_id}/candidates`

Devuelve los candidatos de la consulta KAG de 1 o 2 saltos **para un solo álbum**, con la forma `{album_id, hop, connection_type, evidence_path, detail, source_url}`: una fila por camino, así que un mismo candidato puede aparecer más de una vez si se conecta por caminos distintos. El Resource no conoce al Oyente: no filtra ni corta. Así el agente recibe el contexto a través de MCP Resources filtrados por `selected_ids`, como pide la Prueba 2, y no con un SQL directo desde FastAPI.

| `connection_type` | `hop` | `evidence_path` | `detail` |
|---|---|---|---|
| `documentary_relation` | 1 | `[seleccionado, candidato]`, aunque el Catálogo guarde la relación al revés | `album_relations.documentary_explanation` |
| `shared_musician` | 1 | `[seleccionado, músico, candidato]` | el músico y qué toca en cada disco |
| `same_style` | 1 | `[seleccionado, estilo, candidato]` | el nombre del estilo |
| `same_label` | 1 | `[seleccionado, sello, candidato]` (el sello no tiene id: va su nombre) | el nombre del sello |
| `bridge_musician` | 2 | `[seleccionado, músico, disco intermedio, músico puente, candidato]` | qué dos músicos hacen el puente, y en qué discos |

- **`detail`** es el camino en palabras, en español. Sin él, ni el modelo ni el Oyente tendrían el nombre del músico o la explicación documental: `evidence_path` solo lleva ids.
- **`source_url`** es el de la relación en `documentary_relation`, y el del candidato en las demás.
- **La producción no cuenta.** Los créditos con `role = 'producer'` no forman caminos `shared_musician` ni `bridge_musician`: compartir productor no es una conexión musical. Alfred Lion produjo 8 discos de Blue Note y repetiría lo que ya dice `same_label`. Quien además toca en el disco sí cuenta.
- **2 saltos.** Solo es `bridge_musician` si ninguno de los dos músicos está en las dos puntas: si lo está, ese vínculo ya es de 1 salto.
- **Orden:** por `hop` y, dentro de 1 salto, en el orden de la tabla: de la conexión más fuerte a la más débil. Después, por `album_id` y `evidence_path`.

### Cómo se arma la lista de candidatos que recibe el LLM

El código del grafo lee el Resource de **cada** álbum de `selected_ids` y la Biblioteca personal (`bluejourney://library/{listener_id}`), y arma la lista así:

1. **Saca** los candidatos que están en `selected_ids` o en la Biblioteca personal del Oyente.
2. **Agrupa por `album_id`.** Cada candidato queda como `{album_id, hop, matches, evidence}`:
   - `hop` es el menor salto entre sus caminos;
   - `matches` es la cantidad de álbumes seleccionados con los que conecta;
   - `evidence` es la lista de sus caminos `{connection_type, evidence_path, detail, source_url}`, con la misma forma que `evidence` en la respuesta `recommendations` (§4). Va un camino de cada álbum seleccionado por turno, y dentro de cada uno, en el orden del Resource.
3. **Ordena:** primero los de mayor `matches`; después, los de menor `hop`.
4. **Corta en 8** (el Hard Stop de candidatos). Los que conectan con más de un álbum seleccionado entran primero. Los demás lugares se reparten **intercalando los álbumes seleccionados**: uno de cada álbum por turno, en el orden de `selected_ids`, y dentro de cada álbum por menor `hop`.
5. Si la lista queda vacía, la respuesta es la Abstención `no_candidates`, sin llamar al LLM.

A igual `matches` y `hop` se mantiene el orden de lectura: el de `selected_ids` y, dentro de cada álbum, el del Resource. Si un álbum seleccionado se queda sin candidatos, los demás completan los lugares. Por eso el mismo pedido sobre el mismo estado arma siempre la misma lista.

**Lo que lee el modelo es más corto.** De cada candidato recibe solo los 3 primeros caminos (o uno por álbum seleccionado, si conecta con más de 3) y sin `source_url`. Con todos, una selección de 5 álbumes pasa los 8.000 tokens por minuto del plan gratuito de Groq, que cuenta también los 1.500 de salida. La respuesta al Oyente lleva la `evidence` completa.

Ejemplos (con candidatos ilustrativos):

- **Kind of Blue + Blue Train:** A Love Supreme y Somethin' Else conectan con los dos (`matches: 2`) y quedan primeros. Su `evidence` trae los dos caminos, así el LLM puede explicar que conectan con los dos discos elegidos.
- **Kind of Blue + Folk Singer, con 6 candidatos cada uno y ninguno en común:** quedan 4 de jazz y 4 de blues, no 6 y 2.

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

- **Los botones no son Botones ciegos.** Mandan el mismo `IntentRequest` que la barra, con un `human_intent` fijo. El router elige la skill por las palabras clave del §11 y el agente arma la Propuesta. `n` cuenta los seleccionados que cambiarían: es una ayuda visual, y la compuerta de verdad sigue siendo la del agente (`already_in_library` / `not_in_library`).
- **`current_view`** es la vista en la que está el Oyente al tocar el control. La ficha abierta cuenta como `album_detail`.
- **Selección.** Se mantiene al cambiar de pestaña. Se vacía al recibir Recomendaciones y al resolver una Propuesta. Cambiar de Oyente también la vacía (§2).
- **Recomendaciones.** Al llegar, la webapp pasa a esa vista y la página vuelve arriba. La vista muestra primero sobre qué se pidieron: el `human_intent` y los álbumes de `selected_ids`, con tapa. Abajo va la lista, cada una con su explicación y su `evidence`: se ven los 5 primeros caminos y el resto queda plegado. Si se pidieron sobre más de un álbum, cada camino dice de cuál sale («Con Kind of Blue · …»). Las que ya están en la Biblioteca personal se marcan y no se pueden tildar.
- **Propuesta (`HITL_DIFF_CARD`) en un modal.** Mientras el agente trabaja, el botón dice «El agente prepara la Propuesta…». Después se abre un modal con `human_summary`, la tabla de `diffs` y el `json_patch` plegado como "detalle técnico".
  - El modal **solo se cierra con Aprobar o Cancelar**: no tiene ✕, y Esc o un clic afuera no hacen nada.
  - Si `/cowork/approve` falla (por ejemplo, `503 mcp_disabled`), el error aparece dentro del modal y se puede volver a decidir. Con un error a la vista, el modal ya no dice que no cambió nada: puede no saberse (§6).
  - Si la respuesta es `patch_conflict`, la Biblioteca personal además se vuelve a leer: cambió en otro lado.
  - Si la respuesta es `proposal_already_resolved` o `unknown_proposal`, ya no hay nada que decidir: el modal se cierra, la selección se vacía, el error va al panel y la Biblioteca personal se vuelve a leer.
  - La barra de arriba queda por encima del fondo del modal, así el Oyente puede cambiar de Oyente sin decidir (§2). El resto de la pantalla, también las pestañas, no recibe clics ni foco.
- **Después de `COMMITTED`** la webapp aplica el `json_patch` sobre la Biblioteca personal que tiene en memoria (§7) y pasa a **Mi Biblioteca**.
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
- **Ejecución nativa sin driver de PostgreSQL:** corren con `uv run python scripts/<script>.py` fuera de Docker ([ADR 0002](adr/0002-mcp-proceso-aparte-unico-escritor.md)). Usan `httpx` para llamar a la API, `jsonpatch` para verificar parches y `docker compose exec -T db psql` para comprobar la base.
- **Oyente y aislamiento de estado:** los 4 scripts actúan como el Oyente `ariel` (`X-Listener-Id: ariel`). Cada script es autocontenido y puede correr solo o en cualquier orden: al arrancar resetea únicamente la `personal_library` (a `kind-of-blue-1959` y `folk-singer-1964`) y las `proposals` de `ariel` vía `docker compose exec -T db psql`, sin borrar `audit_log`; las verificaciones de auditoría filtran por los `trace_id` de la propia corrida.
- **Overrides temporales en Docker Compose sin tocar `.env`:** `docker-compose.yml` declara defaults sobreescribibles (`MCP_ENABLED: ${MCP_ENABLED:-true}`, `DEMO_MODE: ${DEMO_MODE:-0}`, `FALLBACK_CHAIN: ${FALLBACK_CHAIN:-groq,openrouter,huggingface,ollama}`, `TURN_TIMEOUT_SECONDS: ${TURN_TIMEOUT_SECONDS:-60}`), y también los demás Hard Stops: `MAX_LLM_CALLS` (2), `LLM_TIMEOUT_SECONDS` (20), `MAX_OUTPUT_TOKENS` (1500) y `MAX_CANDIDATES` (8). Cuando un script necesita cambiar una variable, recrea solo el servicio afectado pasando el override en el entorno del subproceso (`docker compose up -d --force-recreate --no-deps mcp` o `api`), espera a `/health` (hasta 15 s) y restaura la configuración normal en un bloque `finally`. Ningún script modifica `.env`.
- **Con qué servicios habla cada prueba:** los del proyecto y los puertos que elige Docker Compose, con las variables de la terminal primero y `.env` después. Al arrancar, el script deja `mcp` y `api` con esa configuración (no recrea lo que ya la tiene), así también se recupera de una corrida anterior que murió sin restaurar. Restaurar es volver a esa misma configuración, también después de una aserción fallida o de Ctrl+C.
- **La primera aserción que falla corta la prueba:** lo que sigue dependería de un estado que no es el esperado. El script restaura los servicios, escribe el reporte con `FALLIDA` y sale con código distinto de `0`.
- **0 filas modificadas:** se comparan las tablas enteras, de todos los Oyentes, con el `xmin` de cada fila. Así se ve hasta un `UPDATE` que deja los mismos valores.
- **Cuota gratuita del proveedor LLM:** antes de cada vuelta que usa el modelo de verdad, el script espera hasta que pasen 60 s desde la última respuesta del modelo registrada en `audit_log`. `PROOF_LLM_PAUSE_SECONDS` cambia esa pausa (`0` si tu proveedor no la necesita).
- **Sin secretos:** lo que va a la consola y a los archivos pasa por un único punto (`Output`), que oculta los valores de las claves configuradas y los patrones de la auditoría anti-leak.
- **Ocultar una clave no la aprueba:** al terminar, cada prueba busca claves en lo que contestaron los servicios (las respuestas enteras, los Resources, las filas de `psql` del reporte y, en la Prueba 4, las de `audit_log`) tal como llegó, antes de ocultarlas. Si encuentra una, queda `FALLIDA` y dice en qué respuesta o archivo y en qué línea, nunca cuál es. En `docs/pruebas/` queda oculta igual. Esta verificación corre aunque otra ya haya fallado.
- **Mocks de fallo bajo `DEMO_MODE=1`:** en `api` se habilitan dos endpoints de prueba solo cuando `DEMO_MODE=1`:
  - `POST /mock-llm/v1/chat/completions` (proveedor `mock429`): responde siempre `429` con `retry-after: 30` y `{"error": {"message": "simulated rate limit", "type": "rate_limit_exceeded"}}`.
  - `POST /mock-slow/v1/chat/completions` (proveedor `mockslow`): tarda 5 s más que `LLM_TIMEOUT_SECONDS`. Con un `TURN_TIMEOUT_SECONDS` menor provoca `503 time_limit`; si no, provoca la rotación por timeout.
  - Para que estos llamados locales a `127.0.0.1:8000` dentro del mismo contenedor no bloqueen el *event loop* de uvicorn, el cliente LLM de `api` usa `AsyncOpenAI` (o se ejecuta fuera del *event loop* en un threadpool).

### Prueba 1 — Cero Botones Ciegos y apagado del MCP (`proof_1_zero_blind_buttons.py`)

Valida las dos capas de defensa pedidas por la consigna: proceso MCP detenido (demuestra que FastAPI no tiene escrituras locales ni atajos a PostgreSQL) y flag `MCP_ENABLED=false` (demuestra el freno lógico en `/health` y en el middleware `on_call_tool` dentro del único escritor).

1. **Precondición (MCP encendido):** verificar `GET /api/agent-status` → `{"mcp_enabled": true}`, crear una Propuesta pendiente (`AWAITING_HUMAN_APPROVAL`) para `ariel` (por ejemplo sobre `a-love-supreme-1965`) y tomar un snapshot de `personal_library` y `proposals` vía `psql`.
2. **Apagado por detención (`docker compose stop mcp`):**
   - `GET /api/agent-status` → `{"mcp_enabled": false}`.
   - Lecturas vivas: `GET /api/library` y `GET /api/albums` responden `200`.
   - `POST /cowork/intent` (pedido de Recomendación, y pedidos de agregar y de quitar con el `human_intent` fijo de la webapp, §12) y `POST /cowork/approve` sobre la Propuesta pendiente responden `503` con `detail.reason == "mcp_disabled"`.
   - Snapshot posterior en `psql`: 0 filas modificadas en `personal_library` y `proposals`.
3. **Apagado lógico (`MCP_ENABLED=false`):** recrear `mcp` con `MCP_ENABLED=false` y repetir todas las verificaciones del paso 2. Además:
   - una Tool llamada directo al servidor MCP, sin pasar por la API, se rechaza;
   - las mutaciones REST directas (`POST` / `DELETE /api/library`) devuelven `405` o `404` (sin Botones ciegos).
4. **Restauración (`finally`):** levantar `mcp` con `MCP_ENABLED=true` y confirmar `GET /api/agent-status` → `{"mcp_enabled": true}`.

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

1. **Failover determinístico ante `429`:** recrear `api` con `DEMO_MODE=1` y `FALLBACK_CHAIN=mock429,groq,openrouter,huggingface,ollama`; pedir una Recomendación y verificar `200 recommendations` + eventos `LLM_FALLBACK` (`mock429 → groq`) y `RECOMMENDATIONS_DELIVERED` bajo el mismo `trace_id`.
2. **Agotamiento de cadena (`503 llm_unavailable`):** recrear `api` con `DEMO_MODE=1` y `FALLBACK_CHAIN=mock429`; pedir una Recomendación y verificar `503` con `detail.reason == "llm_unavailable"` + evento `LLM_UNAVAILABLE`.
3. **Límite de tiempo de vuelta (`503 time_limit`):** recrear `api` con `DEMO_MODE=1`, `FALLBACK_CHAIN=mockslow` y `TURN_TIMEOUT_SECONDS=2`; pedir una Recomendación y verificar `503` con `detail.reason == "time_limit"` + evento `HARD_STOP`.
4. **Restauración (`finally`):** restaurar `api` con su configuración normal y esperar `/health`.
5. **Trazabilidad punta a punta y exportación:** ejecutar un ciclo HITL completo (Propuesta + Aprobación), invocar `scripts/export_audit_trace.py` para generar `docs/pruebas/audit_trace.jsonl` y validar que ese `trace_id` encadena `INTENT_RECEIVED` → `SKILL_LOADED` → `HITL_PROPOSAL_CREATED` → `HITL_APPROVED` → `MCP_TOOL_COMMITTED` con `selected_ids`, `skill_version`, `mcp_tool`, `reviewed_by` y `json_patch`.
6. **Auditoría anti-leak automatizada:** verificar con `git ls-files` que ni `.env` ni `Credenciales/` están versionados, que `.gitignore` los excluye, que `.env.example` no le da valor a ninguna credencial y que ningún archivo en `docs/pruebas/` contiene claves (`gsk_`, `sk-or-`, `hf_`, `Bearer `).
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
- `docs/pruebas/` contiene únicamente estos 4 `.md` y `docs/pruebas/audit_trace.jsonl` (no existe `docs/pruebas/img/`). Las capturas de la webapp son opcionales y, si se incluyen en el informe, viven en `docs/entregas/entrega_2/informe/img/`.


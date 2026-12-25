# Contratos — `POST /cowork/intent` y salida estructurada del LLM

> [← Índice de contratos](../contratos.md)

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

Los 4 campos son obligatorios. Dentro de `constraints`, `max_recommendations` se puede omitir. Ese 5 es el valor de la API cuando el dato falta: en la webapp, el Oyente elige la cantidad en un selector de 1 a 5 que empieza en 3, y el pedido siempre la lleva ([§12](webapp-y-pruebas.md#12-webapp-qué-pedido-emite-cada-control)).

**Orden de los chequeos.** Cada pedido genera su `trace_id` y pasa por: MCP encendido (`503 mcp_disabled`), Oyente (`400 unknown_listener`), forma del pedido (`422`), álbumes (`404 unknown_album`) y router ([§11](skills-y-mcp.md#11-skills-router-y-mcp-resources)). `INTENT_RECEIVED` se registra cuando el pedido ya es válido, antes de buscar los álbumes: un `404 unknown_album` también deja traza. La única excepción al orden es un cuerpo que no es JSON: responde `422` antes que nada, también con el MCP apagado.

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

`evidence` trae **todos** los caminos que unen el disco con la selección, con la forma del [§11](skills-y-mcp.md#11-skills-router-y-mcp-resources): los primeros cubren a cada álbum seleccionado con su conexión más fuerte.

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
- **`added_at`** va en `null` en la Propuesta. Lo completa el `confirm`, y el patch de `COMMITTED` lo trae con el valor real (ver [§6](aprobacion-y-patch.md#6-post-coworkapprove)).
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

`cause` vale `"none"` si no coincidió ninguna regla del router, o `"ambiguous"` si coincidieron dos o más. En los dos casos no se carga ninguna skill ni se llama al LLM.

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

El validador determinístico ([ADR 0003](../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md)) es el mismo para las tres skills. Controla que:

- la salida se pueda leer como el modelo Pydantic de la skill, sin campos de más;
- venga exactamente uno entre `abstention` y los álbumes elegidos;
- los `album_id` no se repitan y estén entre los válidos de la skill: los candidatos, o los `selected_ids` que indica el comentario de cada modelo;
- en `recommend_albums`, no haya más de `max_recommendations`;
- los textos para el Oyente (`explanation`, `human_summary`, `Abstention.reason`) no estén vacíos, y `explanation` no pase los 400 caracteres;
- en `recommend_albums`, cada `explanation` nombre solo lo que tiene respaldo (el **control de nombres**).

**Control de nombres.** Está **encendido por defecto** y se apaga con `NAME_CONTROL_ENABLED=false`. Se midió dos veces en [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50) con Groq real. En 20 pedidos causó 2 Abstenciones, porque el modelo recibía caminos puente que el control no acepta. Sin mandarle esos caminos, en 10 pedidos no hubo correcciones ni Abstenciones.

Busca en cada `explanation` los músicos, títulos y sellos del Catálogo semilla y rechaza los que no estén permitidos. Son permitidos los que nombra la evidencia de esa Recomendación, más el título y el artista principal del álbum recomendado y de los seleccionados. Los demás músicos y el sello de la ficha de un álbum seleccionado no alcanzan si la evidencia no los nombra.

- **Cómo reconoce un nombre:** sin distinguir mayúsculas, tildes ni signos. De un músico, el nombre completo o el apellido; si varios comparten apellido, como Jones, alcanza con que uno esté permitido. Busca primero los nombres más largos: «Moanin' in the Moonlight» no cuenta como «Moanin'».
- **Qué evidencia cuenta:** toda la de la Recomendación, incluso la que el modelo no recibió, salvo los caminos `bridge_musician` de un álbum seleccionado que también tiene una conexión directa. Uno de los que unen Kind of Blue con Blue Train pasa por Cannonball Adderley, que no toca en Blue Train: si contara, la explicación podría ubicarlo ahí. El modelo tampoco recibe esos caminos ([§11](skills-y-mcp.md#cómo-se-arma-la-lista-de-candidatos-que-recibe-el-llm)); el Oyente los sigue viendo en la `evidence` de la respuesta.
- **Qué dice el error:** qué nombre sobra y en qué Recomendación.
- **Qué no ve:** una afirmación falsa que usa solo nombres permitidos, un estilo que el disco no tiene, los nombres de pila sueltos («Miles»), lo que no está en el Catálogo semilla y las frases sobre cómo suena un disco. Eso queda en manos de las reglas de la `SKILL.md`.

Si falla, registra `VALIDATION_FAILED` y pide una corrección: el mismo pedido con un campo más, `correction: {rejected_answer, error}`. `rejected_answer` es lo que contestó el modelo, tal cual, y `error` junta todo lo que estuvo mal, en inglés como las `SKILL.md`. Si la corrección también falla, responde con una Abstención `validation_failed`. Nunca hay más de 2 respuestas del modelo por vuelta.

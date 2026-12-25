# PRUEBA 2 — Selección contextual y carga de skills

> Lo generó `scripts/proof_2_contextual_skills.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 25/12/2026 15:43:50 (UTC-0300)
- **Veredicto:** **APROBADA**

## Preparación

Se reiniciaron la Biblioteca personal y las Propuestas de `ariel`. No se tocó a otros Oyentes ni se borró `audit_log`.

## 1. Pedir Recomendaciones carga `recommend_albums`

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "kind-of-blue-1959"
  ],
  "current_view": "album_detail",
  "human_intent": "recomendame discos parecidos a este",
  "constraints": {
    "max_recommendations": 3
  }
}
```

Respuesta: `HTTP 200`

```json
{
  "response_type": "recommendations",
  "trace_id": "ae796d0b-f4fc-4ff4-999c-051d610b77de",
  "skill": "recommend_albums",
  "recommendations": [
    {
      "album_id": "a-love-supreme-1965",
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "explanation": "John Coltrane tocó el saxo tenor en Kind of Blue y luego grabó A Love Supreme como líder; ambos discos son de jazz modal (se improvisa sobre escalas, no sobre acordes que cambian rápido).",
      "evidence": [
        {
          "connection_type": "documentary_relation",
          "evidence_path": [
            "kind-of-blue-1959",
            "a-love-supreme-1965"
          ],
          "detail": "Coltrane tocó en Kind of Blue y después llevó el enfoque modal todavía más lejos en su carrera como líder. A Love Supreme es uno de sus discos modales.",
          "source_url": "https://en.wikipedia.org/wiki/Kind_of_Blue"
        },
        {
          "connection_type": "shared_musician",
          "evidence_path": [
            "kind-of-blue-1959",
            "john-coltrane",
            "a-love-supreme-1965"
          ],
          "detail": "John Coltrane: saxo tenor en Kind of Blue; voz y saxo tenor en A Love Supreme",
          "source_url": "https://musicbrainz.org/release-group/77cf47ba-58cd-3f3d-a5f9-79bf89860421"
        },
        {
          "connection_type": "same_style",
          "evidence_path": [
            "kind-of-blue-1959",
            "jazz-modal",
            "a-love-supreme-1965"
          ],
          "detail": "Jazz modal",
          "source_url": "https://musicbrainz.org/release-group/77cf47ba-58cd-3f3d-a5f9-79bf89860421"
        }
      ]
    },
    {
      "album_id": "giant-steps-1960",
      "title": "Giant Steps",
      "artist": "John Coltrane",
      "explanation": "Jimmy Cobb y John Coltrane, que tocaron en Kind of Blue, también aparecen en Giant Steps; el álbum sigue la línea de jazz modal (se improvisa sobre escalas, no sobre acordes que cambian rápido).",
      "evidence": [
        {
          "connection_type": "documentary_relation",
          "evidence_path": [
            "kind-of-blue-1959",
            "giant-steps-1960"
          ],
          "detail": "Las sesiones principales de Giant Steps fueron en mayo de 1959, dos semanas después de que Coltrane participara en la última sesión de Kind of Blue.",
          "source_url": "https://en.wikipedia.org/wiki/Giant_Steps"
        },
        {
          "connection_type": "shared_musician",
          "evidence_path": [
            "kind-of-blue-1959",
            "jimmy-cobb",
            "giant-steps-1960"
          ],
          "detail": "Jimmy Cobb: batería en Kind of Blue; batería en Giant Steps",
          "source_url": "https://musicbrainz.org/release-group/2cdca11d-3e45-3152-93e5-4d2a4ddb1bc6"
        },
        {
          "connection_type": "shared_musician",
          "evidence_path": [
            "kind-of-blue-1959",
            "john-coltrane",
            "giant-steps-1960"
          ],
          "detail": "John Coltrane: saxo tenor en Kind of Blue; saxo tenor en Giant Steps",
          "source_url": "https://musicbrainz.org/release-group/2cdca11d-3e45-3152-93e5-4d2a4ddb1bc6"
        },
        {
          "connection_type": "shared_musician",
          "evidence_path": [
            "kind-of-blue-1959",
            "paul-chambers",
            "giant-steps-1960"
          ],
          "detail": "Paul Chambers: contrabajo en Kind of Blue; contrabajo en Giant Steps",
          "source_url": "https://musicbrainz.org/release-group/2cdca11d-3e45-3152-93e5-4d2a4ddb1bc6"
        },
        {
          "connection_type": "shared_musician",
          "evidence_path": [
            "kind-of-blue-1959",
            "wynton-kelly",
            "giant-steps-1960"
          ],
          "detail": "Wynton Kelly: piano en Kind of Blue; piano en Giant Steps",
          "source_url": "https://musicbrainz.org/release-group/2cdca11d-3e45-3152-93e5-4d2a4ddb1bc6"
        }
      ]
    },
    {
      "album_id": "mingus-ah-um-1959",
      "title": "Mingus Ah Um",
      "artist": "Charles Mingus",
      "explanation": "Ambos discos salieron por Columbia en 1959, lo que los une por el mismo sello discográfico.",
      "evidence": [
        {
          "connection_type": "documentary_relation",
          "evidence_path": [
            "kind-of-blue-1959",
            "mingus-ah-um-1959"
          ],
          "detail": "Los dos son de 1959, un año de obras maestras para el jazz, y salieron por Columbia.",
          "source_url": "https://en.wikipedia.org/wiki/Charles_Mingus"
        },
        {
          "connection_type": "same_label",
          "evidence_path": [
            "kind-of-blue-1959",
            "Columbia",
            "mingus-ah-um-1959"
          ],
          "detail": "Columbia",
          "source_url": "https://musicbrainz.org/release-group/48ec720b-2fc2-35dd-8130-5b186c4abcbc"
        }
      ]
    }
  ]
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es `recommendations`

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = 'ae796d0b-f4fc-4ff4-999c-051d610b77de'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25T18:44:30.387393+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 3}, "current_view": "album_detail", "human_intent": "recomendame discos parecidos a este", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-25T18:44:30.532003+00:00 | SKILL_LOADED | ariel | recommend_albums | NULL | NULL | NULL | {"skill_version": "1.3.0"} |
| 2026-12-25T18:44:31.450297+00:00 | LLM_ANSWERED | ariel | recommend_albums | NULL | NULL | NULL | {"model": "openai/gpt-oss-20b", "provider": "groq", "diagnostics": {"duration_ms": 807, "finish_reason": "stop", "reasoning_tokens": 73, "requests_per_day_limit": 100, "tokens_per_minute_limit": 8000, "requests_per_day_remaining": 88, "tokens_per_minute_remaining": 4458, "requests_per_day_reset_seconds": 10368.0, "tokens_per_minute_reset_seconds": 26.564}, "input_tokens": 3448, "output_tokens": 262} |
| 2026-12-25T18:44:31.5535+00:00 | RECOMMENDATIONS_DELIVERED | ariel | recommend_albums | NULL | NULL | NULL | {"album_ids": ["a-love-supreme-1965", "giant-steps-1960", "mingus-ah-um-1959"]} |

- ✅ La auditoría registra la selección del Oyente
- ✅ Hay un solo `SKILL_LOADED`, el de `recommend_albums`
- ✅ Hay entre 1 y 3 Recomendaciones
- ✅ Toda la evidencia de `a-love-supreme-1965` lo une con `kind-of-blue-1959`
- ✅ Toda la evidencia de `giant-steps-1960` lo une con `kind-of-blue-1959`
- ✅ Toda la evidencia de `mingus-ah-um-1959` lo une con `kind-of-blue-1959`

```http
GET /api/library
X-Listener-Id: ariel
```

Respuesta: `HTTP 200`

```json
{
  "library": {
    "folk-singer-1964": {
      "title": "Folk Singer",
      "artist": "Muddy Waters",
      "added_at": "2026-12-25T18:43:52.550174Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:43:52.550174Z",
      "proposal_id": null
    }
  }
}
```

- ✅ Ningún disco recomendado está en la Biblioteca personal

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
SELECT xmin::text AS row_version, proposals.* FROM proposals;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |
| `proposals` | 0 | 0 | 0 |

- ✅ 0 filas modificadas en `personal_library`
- ✅ 0 filas modificadas en `proposals`

## 2. Pedir un alta carga `add_to_library`

Se selecciona `a-love-supreme-1965`, el primer disco que recomendó el agente en el paso 1.

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "a-love-supreme-1965"
  ],
  "current_view": "recommendations",
  "human_intent": "agregá los discos seleccionados a mi biblioteca",
  "constraints": {
    "max_recommendations": 5
  }
}
```

Respuesta: `HTTP 200`

```json
{
  "ui_component": "HITL_DIFF_CARD",
  "proposal": {
    "proposal_id": "HITL-257C610C",
    "status": "AWAITING_HUMAN_APPROVAL",
    "human_summary": "Agregar A Love Supreme a tu Biblioteca personal.",
    "diffs": [
      {
        "id": "a-love-supreme-1965",
        "field": "in_personal_library",
        "current_value": false,
        "proposed_value": true,
        "album": {
          "title": "A Love Supreme",
          "artist": "John Coltrane"
        }
      }
    ],
    "json_patch": [
      {
        "op": "add",
        "path": "/library/a-love-supreme-1965",
        "value": {
          "title": "A Love Supreme",
          "artist": "John Coltrane",
          "added_at": null,
          "proposal_id": "HITL-257C610C"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "00f98c73-5c88-4a27-b68a-07117d4c4cb9",
  "skill": "add_to_library"
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es `proposal`

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = '00f98c73-5c88-4a27-b68a-07117d4c4cb9'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25T18:45:31.737433+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "recommendations", "human_intent": "agregá los discos seleccionados a mi biblioteca", "selected_ids": ["a-love-supreme-1965"]} |
| 2026-12-25T18:45:31.770382+00:00 | SKILL_LOADED | ariel | add_to_library | NULL | NULL | NULL | {"skill_version": "1.0.0"} |
| 2026-12-25T18:45:32.314493+00:00 | LLM_ANSWERED | ariel | add_to_library | NULL | NULL | NULL | {"model": "openai/gpt-oss-20b", "provider": "groq", "diagnostics": {"duration_ms": 448, "finish_reason": "stop", "reasoning_tokens": 49, "requests_per_day_limit": 100, "tokens_per_minute_limit": 8000, "requests_per_day_remaining": 87, "tokens_per_minute_remaining": 5262, "requests_per_day_reset_seconds": 11232.0, "tokens_per_minute_reset_seconds": 20.535}, "input_tokens": 1238, "output_tokens": 97} |
| 2026-12-25T18:45:32.351066+00:00 | HITL_PROPOSAL_CREATED | ariel | add_to_library | propose_add_to_library | HITL-257C610C | NULL | {"json_patch": [{"op": "add", "path": "/library/a-love-supreme-1965", "value": {"title": "A Love Supreme", "artist": "John Coltrane", "added_at": null, "proposal_id": "HITL-257C610C"}}], "selected_ids": ["a-love-supreme-1965"], "skill_version": "1.0.0"} |

- ✅ La auditoría registra la selección del Oyente
- ✅ Hay un solo `SKILL_LOADED`, el de `add_to_library`
- ✅ La Propuesta espera la aprobación
- ✅ El diff tiene solo el álbum seleccionado

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| folk-singer-1964 | NULL | 2026-12-25T18:43:52.550174+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:43:52.550174+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-257C610C | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-25T18:45:32.348141+00:00 | NULL | NULL |

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |

- ✅ 0 filas modificadas en `personal_library`

## 3. Pedir una baja carga `remove_from_library`

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "folk-singer-1964"
  ],
  "current_view": "personal_library",
  "human_intent": "quitá los discos seleccionados de mi biblioteca",
  "constraints": {
    "max_recommendations": 5
  }
}
```

Respuesta: `HTTP 200`

```json
{
  "ui_component": "HITL_DIFF_CARD",
  "proposal": {
    "proposal_id": "HITL-1B22EA5E",
    "status": "AWAITING_HUMAN_APPROVAL",
    "human_summary": "Quitar Folk Singer de tu Biblioteca personal.",
    "diffs": [
      {
        "id": "folk-singer-1964",
        "field": "in_personal_library",
        "current_value": true,
        "proposed_value": false,
        "album": {
          "title": "Folk Singer",
          "artist": "Muddy Waters"
        }
      }
    ],
    "json_patch": [
      {
        "op": "remove",
        "path": "/library/folk-singer-1964"
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "4a39bdc9-c8b5-40da-a536-a0edeb40593e",
  "skill": "remove_from_library"
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es `proposal`

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = '4a39bdc9-c8b5-40da-a536-a0edeb40593e'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25T18:46:32.60035+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "personal_library", "human_intent": "quitá los discos seleccionados de mi biblioteca", "selected_ids": ["folk-singer-1964"]} |
| 2026-12-25T18:46:32.635338+00:00 | SKILL_LOADED | ariel | remove_from_library | NULL | NULL | NULL | {"skill_version": "1.0.0"} |
| 2026-12-25T18:46:33.127087+00:00 | LLM_ANSWERED | ariel | remove_from_library | NULL | NULL | NULL | {"model": "openai/gpt-oss-20b", "provider": "groq", "diagnostics": {"duration_ms": 412, "finish_reason": "stop", "reasoning_tokens": 48, "requests_per_day_limit": 100, "tokens_per_minute_limit": 8000, "requests_per_day_remaining": 86, "tokens_per_minute_remaining": 6519, "requests_per_day_reset_seconds": 12096.0, "tokens_per_minute_reset_seconds": 11.107}, "input_tokens": 1219, "output_tokens": 94} |
| 2026-12-25T18:46:33.166953+00:00 | HITL_PROPOSAL_CREATED | ariel | remove_from_library | propose_remove_from_library | HITL-1B22EA5E | NULL | {"json_patch": [{"op": "remove", "path": "/library/folk-singer-1964"}], "selected_ids": ["folk-singer-1964"], "skill_version": "1.0.0"} |

- ✅ La auditoría registra la selección del Oyente
- ✅ Hay un solo `SKILL_LOADED`, el de `remove_from_library`
- ✅ La Propuesta espera la aprobación
- ✅ El diff tiene solo el álbum seleccionado

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| folk-singer-1964 | NULL | 2026-12-25T18:43:52.550174+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:43:52.550174+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-257C610C | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-25T18:45:32.348141+00:00 | NULL | NULL |
| HITL-1B22EA5E | remove_from_library | AWAITING_HUMAN_APPROVAL | ["folk-singer-1964"] | 2026-12-25T18:46:33.164653+00:00 | NULL | NULL |

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |

- ✅ 0 filas modificadas en `personal_library`

## 4. Un texto sin disparadores no carga ninguna skill

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "kind-of-blue-1959"
  ],
  "current_view": "catalog",
  "human_intent": "hola, ¿cómo andás?",
  "constraints": {
    "max_recommendations": 5
  }
}
```

Respuesta: `HTTP 200`

```json
{
  "response_type": "no_skill",
  "trace_id": "5dab4628-1b59-40fb-8546-95467a8128be",
  "cause": "none",
  "message": "No entendí qué querés hacer con tu selección. Probá con «recomendame…», «agregá…» o «quitá…». Se agrega desde el Catálogo, la ficha o Recomendaciones, y se quita desde Mi Biblioteca o la ficha."
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es `no_skill`
- ✅ La causa es `none`

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = '5dab4628-1b59-40fb-8546-95467a8128be'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25T18:46:35.129675+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "catalog", "human_intent": "hola, ¿cómo andás?", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-25T18:46:35.159207+00:00 | ROUTER_NO_SKILL | ariel | NULL | NULL | NULL | NULL | {"cause": "none"} |

- ✅ La auditoría registra la selección del Oyente
- ✅ No hay ningún `SKILL_LOADED`
- ✅ Después del pedido, la vuelta solo registra `ROUTER_NO_SKILL` con su causa

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
SELECT xmin::text AS row_version, proposals.* FROM proposals;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |
| `proposals` | 2 | 2 | 0 |

- ✅ 0 filas modificadas en `personal_library`
- ✅ 0 filas modificadas en `proposals`

## 5. Un texto con disparadores de dos skills tampoco carga ninguna

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "kind-of-blue-1959"
  ],
  "current_view": "catalog",
  "human_intent": "recomendame y agregá a mi biblioteca",
  "constraints": {
    "max_recommendations": 5
  }
}
```

Respuesta: `HTTP 200`

```json
{
  "response_type": "no_skill",
  "trace_id": "27837aab-5535-4fd3-8164-38606d436f92",
  "cause": "ambiguous",
  "message": "No me queda claro qué querés hacer. Probá con «recomendame…», «agregá…» o «quitá…»."
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es `no_skill`
- ✅ La causa es `ambiguous`

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = '27837aab-5535-4fd3-8164-38606d436f92'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25T18:46:36.775262+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "catalog", "human_intent": "recomendame y agregá a mi biblioteca", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-25T18:46:36.808873+00:00 | ROUTER_NO_SKILL | ariel | NULL | NULL | NULL | NULL | {"cause": "ambiguous"} |

- ✅ La auditoría registra la selección del Oyente
- ✅ No hay ningún `SKILL_LOADED`
- ✅ Después del pedido, la vuelta solo registra `ROUTER_NO_SKILL` con su causa

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
SELECT xmin::text AS row_version, proposals.* FROM proposals;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |
| `proposals` | 2 | 2 | 0 |

- ✅ 0 filas modificadas en `personal_library`
- ✅ 0 filas modificadas en `proposals`

## 6. Los MCP Resources responden filtrados por `selected_ids`

El agente lee `bluejourney://album/{album_id}/candidates` una vez por cada álbum de `selected_ids`. Acá se lee el mismo Resource para la selección del paso 1 (`kind-of-blue-1959`) y para otra (`folk-singer-1964`).

**MCP Resource `bluejourney://album/kind-of-blue-1959/candidates`**

```json
[
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "kind-of-blue-1959",
      "a-love-supreme-1965"
    ],
    "detail": "Coltrane tocó en Kind of Blue y después llevó el enfoque modal todavía más lejos en su carrera como líder. A Love Supreme es uno de sus discos modales.",
    "source_url": "https://en.wikipedia.org/wiki/Kind_of_Blue",
    "album_id": "a-love-supreme-1965",
    "hop": 1
  },
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "kind-of-blue-1959",
      "giant-steps-1960"
    ],
    "detail": "Las sesiones principales de Giant Steps fueron en mayo de 1959, dos semanas después de que Coltrane participara en la última sesión de Kind of Blue.",
    "source_url": "https://en.wikipedia.org/wiki/Giant_Steps",
    "album_id": "giant-steps-1960",
    "hop": 1
  },
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "kind-of-blue-1959",
      "milestones-1958"
    ],
    "detail": "El tema «Milestones» fue la primera composición modal de Miles Davis. Conforme con el resultado, preparó Kind of Blue como un disco entero basado en esa idea.",
    "source_url": "https://en.wikipedia.org/wiki/Kind_of_Blue",
    "album_id": "milestones-1958",
    "hop": 1
  },
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "kind-of-blue-1959",
      "mingus-ah-um-1959"
    ],
… (recortado en el reporte: 419 líneas más)
```

- ✅ Los 37 caminos salen de `kind-of-blue-1959`

**MCP Resource `bluejourney://album/folk-singer-1964/candidates`**

```json
[
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "folk-singer-1964",
      "i-left-my-blues-in-san-francisco-1967"
    ],
    "detail": "Buddy Guy quedó bajo la influencia de Muddy Waters al poco tiempo de llegar a Chicago, y en los años 60 lo acompañó como guitarrista de sesión en Chess.",
    "source_url": "https://en.wikipedia.org/wiki/Buddy_Guy",
    "album_id": "i-left-my-blues-in-san-francisco-1967",
    "hop": 1
  },
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "folk-singer-1964",
      "king-of-the-delta-blues-singers-1961"
    ],
    "detail": "Muddy Waters aprendió de joven copiando a músicos del Delta como Son House y Robert Johnson. En Folk Singer vuelve al formato acústico.",
    "source_url": "https://en.wikipedia.org/wiki/Muddy_Waters",
    "album_id": "king-of-the-delta-blues-singers-1961",
    "hop": 1
  },
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "folk-singer-1964",
      "midnight-blue-1963"
    ],
    "detail": "Kenny Burrell nombra a Muddy Waters entre sus influencias, junto con guitarristas de jazz como Charlie Christian.",
    "source_url": "https://en.wikipedia.org/wiki/Kenny_Burrell",
    "album_id": "midnight-blue-1963",
    "hop": 1
  },
  {
    "connection_type": "documentary_relation",
    "evidence_path": [
      "folk-singer-1964",
      "moanin-in-the-moonlight-1959"
    ],
… (recortado en el reporte: 90 líneas más)
```

- ✅ Los 11 caminos salen de `folk-singer-1964`

**Cuántos caminos llevan a cada candidato, según el álbum seleccionado**

| candidato | `kind-of-blue-1959` | `folk-singer-1964` |
| --- | --- | --- |
| `a-love-supreme-1965` | 3 | 0 |
| `blue-train-1957` | 4 | 0 |
| `brilliant-corners-1957` | 1 | 0 |
| `giant-steps-1960` | 5 | 0 |
| `i-left-my-blues-in-san-francisco-1967` | 0 | 4 |
| `king-of-the-delta-blues-singers-1961` | 1 | 2 |
| `maiden-voyage-1965` | 1 | 0 |
| `midnight-blue-1963` | 0 | 1 |
| `milestones-1958` | 7 | 0 |
| `mingus-ah-um-1959` | 2 | 0 |
| `moanin-1958` | 4 | 0 |
| `moanin-in-the-moonlight-1959` | 0 | 4 |
| `somethin-else-1958` | 2 | 0 |
| `speak-no-evil-1966` | 2 | 0 |
| `sunday-at-the-village-vanguard-1961` | 2 | 0 |
| `the-real-mccoy-1967` | 3 | 0 |

- ✅ `kind-of-blue-1959` trae candidatos que `folk-singer-1964` no trae
- ✅ `folk-singer-1964` trae candidatos que `kind-of-blue-1959` no trae
- ✅ La evidencia que entregó el agente en el paso 1 es la del Resource de `kind-of-blue-1959`, camino por camino

## Claves en lo que contestaron los servicios

- ✅ Ninguna respuesta ni fila de la base traía una clave. Se busca antes de ocultarlas

## Veredicto: APROBADA

Se cumplieron las 47 verificaciones.

# PRUEBA 2 — Selección contextual y carga de skills

> Lo generó `scripts/proof_2_contextual_skills.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 22/12/2026 00:09:13 (UTC-0300)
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
  "trace_id": "fd745ac9-a9e2-4028-bb1a-873fa343c926",
  "skill": "recommend_albums",
  "recommendations": [
    {
      "album_id": "a-love-supreme-1965",
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "explanation": "John Coltrane tocó el saxo tenor en Kind of Blue y, años después, lideró A Love Supreme, un disco modal que profundiza ese estilo. La relación documental muestra cómo el enfoque modal se expandió en su carrera.",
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
      "explanation": "Jimmy Cobb y John Coltrane, que también aparecieron en Kind of Blue, son los mismos músicos en Giant Steps. El disco mantiene la energía de la sesión de 1959 y ofrece un nuevo lenguaje armónico.",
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
      "album_id": "sunday-at-the-village-vanguard-1961",
      "title": "Sunday at the Village Vanguard",
      "artist": "Bill Evans",
      "explanation": "Bill Evans, quien tocó el piano en Kind of Blue, formó el trío que grabó Sunday at the Village Vanguard. La conexión documental destaca su salida de la banda de Miles y la creación de un sonido más íntimo y lírico.",
      "evidence": [
        {
          "connection_type": "documentary_relation",
          "evidence_path": [
            "kind-of-blue-1959",
            "sunday-at-the-village-vanguard-1961"
          ],
          "detail": "Bill Evans volvió al sexteto de Miles Davis a comienzos de 1959 para grabar Kind of Blue. A fines de ese año dejó la banda y armó el trío con Scott LaFaro y Paul Motian que suena en el Village Vanguard.",
          "source_url": "https://en.wikipedia.org/wiki/Bill_Evans"
        },
        {
          "connection_type": "shared_musician",
          "evidence_path": [
            "kind-of-blue-1959",
            "bill-evans",
            "sunday-at-the-village-vanguard-1961"
          ],
          "detail": "Bill Evans: piano en Kind of Blue; piano en Sunday at the Village Vanguard",
          "source_url": "https://musicbrainz.org/release-group/79a8fca9-2678-3c9c-a18f-b6f715d2375d"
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
WHERE trace_id = 'fd745ac9-a9e2-4028-bb1a-873fa343c926'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T03:09:53.754431+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 3}, "current_view": "album_detail", "human_intent": "recomendame discos parecidos a este", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-22T03:09:53.889082+00:00 | SKILL_LOADED | ariel | recommend_albums | NULL | NULL | NULL | {"skill_version": "1.1.0"} |
| 2026-12-22T03:09:55.025972+00:00 | RECOMMENDATIONS_DELIVERED | ariel | recommend_albums | NULL | NULL | NULL | {"album_ids": ["a-love-supreme-1965", "giant-steps-1960", "sunday-at-the-village-vanguard-1961"]} |

- ✅ La auditoría registra la selección del Oyente
- ✅ Hay un solo `SKILL_LOADED`, el de `recommend_albums`
- ✅ Hay entre 1 y 3 Recomendaciones
- ✅ Toda la evidencia de `a-love-supreme-1965` lo une con `kind-of-blue-1959`
- ✅ Toda la evidencia de `giant-steps-1960` lo une con `kind-of-blue-1959`
- ✅ Toda la evidencia de `sunday-at-the-village-vanguard-1961` lo une con `kind-of-blue-1959`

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
      "added_at": "2026-12-22T03:09:15.591330Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:09:15.591330Z",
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
    "proposal_id": "HITL-5CC51AF2",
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
          "proposal_id": "HITL-5CC51AF2"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "1ce090f4-a560-48ef-a04c-9e40af2af902",
  "skill": "add_to_library"
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es `proposal`

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = '1ce090f4-a560-48ef-a04c-9e40af2af902'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T03:10:55.311664+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "recommendations", "human_intent": "agregá los discos seleccionados a mi biblioteca", "selected_ids": ["a-love-supreme-1965"]} |
| 2026-12-22T03:10:55.346878+00:00 | SKILL_LOADED | ariel | add_to_library | NULL | NULL | NULL | {"skill_version": "1.0.0"} |
| 2026-12-22T03:10:55.873273+00:00 | HITL_PROPOSAL_CREATED | ariel | add_to_library | propose_add_to_library | HITL-5CC51AF2 | NULL | {"json_patch": [{"op": "add", "path": "/library/a-love-supreme-1965", "value": {"title": "A Love Supreme", "artist": "John Coltrane", "added_at": null, "proposal_id": "HITL-5CC51AF2"}}], "selected_ids": ["a-love-supreme-1965"], "skill_version": "1.0.0"} |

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
| folk-singer-1964 | NULL | 2026-12-22T03:09:15.59133+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:09:15.59133+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-5CC51AF2 | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T03:10:55.87011+00:00 | NULL | NULL |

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
    "proposal_id": "HITL-19660B45",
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
  "trace_id": "dd0dafe8-830e-4e19-877e-aba164009dff",
  "skill": "remove_from_library"
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es `proposal`

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = 'dd0dafe8-830e-4e19-877e-aba164009dff'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T03:11:56.187869+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "personal_library", "human_intent": "quitá los discos seleccionados de mi biblioteca", "selected_ids": ["folk-singer-1964"]} |
| 2026-12-22T03:11:56.226633+00:00 | SKILL_LOADED | ariel | remove_from_library | NULL | NULL | NULL | {"skill_version": "1.0.0"} |
| 2026-12-22T03:11:56.890237+00:00 | HITL_PROPOSAL_CREATED | ariel | remove_from_library | propose_remove_from_library | HITL-19660B45 | NULL | {"json_patch": [{"op": "remove", "path": "/library/folk-singer-1964"}], "selected_ids": ["folk-singer-1964"], "skill_version": "1.0.0"} |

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
| folk-singer-1964 | NULL | 2026-12-22T03:09:15.59133+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:09:15.59133+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-5CC51AF2 | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T03:10:55.87011+00:00 | NULL | NULL |
| HITL-19660B45 | remove_from_library | AWAITING_HUMAN_APPROVAL | ["folk-singer-1964"] | 2026-12-22T03:11:56.888071+00:00 | NULL | NULL |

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
  "trace_id": "441c1cfb-6e94-4a26-a5e2-afdfae3bea20",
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
WHERE trace_id = '441c1cfb-6e94-4a26-a5e2-afdfae3bea20'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T03:11:58.805273+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "catalog", "human_intent": "hola, ¿cómo andás?", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-22T03:11:58.839142+00:00 | ROUTER_NO_SKILL | ariel | NULL | NULL | NULL | NULL | {"cause": "none"} |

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
  "trace_id": "a84a2cda-19ca-475c-9b56-13bd9374d84d",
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
WHERE trace_id = 'a84a2cda-19ca-475c-9b56-13bd9374d84d'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T03:12:00.513936+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 5}, "current_view": "catalog", "human_intent": "recomendame y agregá a mi biblioteca", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-22T03:12:00.549685+00:00 | ROUTER_NO_SKILL | ariel | NULL | NULL | NULL | NULL | {"cause": "ambiguous"} |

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

# PRUEBA 3 — Freno HITL, diff exacto y JSON Patch

> Lo generó `scripts/proof_3_hitl_diff_patch.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 21/12/2026 23:26:14 (UTC-0300)
- **Veredicto:** **APROBADA**

## Preparación

Se reiniciaron la Biblioteca personal y las Propuestas de `ariel`. No se tocó a otros Oyentes ni se borró `audit_log`.

## 1. Alta aprobada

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
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    }
  }
}
```

- ✅ `GET /api/library` responde `200`

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "a-love-supreme-1965"
  ],
  "current_view": "catalog",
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
    "proposal_id": "HITL-88A5D256",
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
          "proposal_id": "HITL-88A5D256"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "ddcc251b-4296-404c-a364-a5d399bcf3c5",
  "skill": "add_to_library"
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es una Propuesta
- ✅ Se muestra como tarjeta de diff
- ✅ La Propuesta espera la aprobación
- ✅ El diff muestra solo `a-love-supreme-1965`, de `false` a `true`
- ✅ El JSON Patch trae solo ese cambio, con `op: add`

**Antes de decidir, la Biblioteca personal sigue igual**

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| folk-singer-1964 | NULL | 2026-12-22T02:26:16.387244+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T02:26:16.387244+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-88A5D256 | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T02:27:10.37431+00:00 | NULL | NULL |

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |

- ✅ 0 filas modificadas en `personal_library`

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-88A5D256",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "COMMITTED",
  "proposal_id": "HITL-88A5D256",
  "trace_id": "ddcc251b-4296-404c-a364-a5d399bcf3c5",
  "json_patch": [
    {
      "op": "add",
      "path": "/library/a-love-supreme-1965",
      "value": {
        "title": "A Love Supreme",
        "artist": "John Coltrane",
        "added_at": "2026-12-22T02:27:11.535798Z",
        "proposal_id": "HITL-88A5D256"
      }
    }
  ]
}
```

- ✅ La aprobación responde `200`
- ✅ El cambio quedó aplicado
- ✅ Se aplicó el mismo JSON Patch que mostró la Propuesta, salvo `added_at`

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
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T02:27:11.535798Z",
      "proposal_id": "HITL-88A5D256"
    }
  }
}
```

- ✅ `GET /api/library` responde `200`

**La Biblioteca personal anterior con el JSON Patch de `COMMITTED` aplicado (`jsonpatch.apply_patch`)**

```json
{
  "library": {
    "folk-singer-1964": {
      "title": "Folk Singer",
      "artist": "Muddy Waters",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T02:27:11.535798Z",
      "proposal_id": "HITL-88A5D256"
    }
  }
}
```

- ✅ Da exactamente el `GET /api/library` posterior

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-88A5D256';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-88A5D256 | add_to_library | COMMITTED | ariel | 2026-12-22T02:27:11.535798+00:00 |

- ✅ En la base, la Propuesta quedó `COMMITTED`
- ✅ La resolvió `ariel`

```sql
SELECT listener_id, album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel' AND album_id = 'a-love-supreme-1965';
```

| listener_id | album_id | proposal_id | added_at |
| --- | --- | --- | --- |
| ariel | a-love-supreme-1965 | HITL-88A5D256 | 2026-12-22T02:27:11.535798+00:00 |

- ✅ La fila nueva tiene el `proposal_id` de la Propuesta
- ✅ El `added_at` de `COMMITTED` es la fecha real de la fila

## 2. `nicolas` no puede aprobarla, y `ariel` la cancela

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
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T02:27:11.535798Z",
      "proposal_id": "HITL-88A5D256"
    }
  }
}
```

- ✅ `GET /api/library` responde `200`

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "giant-steps-1960"
  ],
  "current_view": "catalog",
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
    "proposal_id": "HITL-876244BA",
    "status": "AWAITING_HUMAN_APPROVAL",
    "human_summary": "Agregar Giant Steps a tu Biblioteca personal.",
    "diffs": [
      {
        "id": "giant-steps-1960",
        "field": "in_personal_library",
        "current_value": false,
        "proposed_value": true,
        "album": {
          "title": "Giant Steps",
          "artist": "John Coltrane"
        }
      }
    ],
    "json_patch": [
      {
        "op": "add",
        "path": "/library/giant-steps-1960",
        "value": {
          "title": "Giant Steps",
          "artist": "John Coltrane",
          "added_at": null,
          "proposal_id": "HITL-876244BA"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "19cab898-4cec-4760-b0f5-7ac728c797ae",
  "skill": "add_to_library"
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es una Propuesta
- ✅ Se muestra como tarjeta de diff
- ✅ La Propuesta espera la aprobación
- ✅ El diff muestra solo `giant-steps-1960`, de `false` a `true`
- ✅ El JSON Patch trae solo ese cambio, con `op: add`

**Antes de decidir, la Biblioteca personal sigue igual**

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| a-love-supreme-1965 | HITL-88A5D256 | 2026-12-22T02:27:11.535798+00:00 |
| folk-singer-1964 | NULL | 2026-12-22T02:26:16.387244+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T02:26:16.387244+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-88A5D256 | add_to_library | COMMITTED | ["a-love-supreme-1965"] | 2026-12-22T02:27:10.37431+00:00 | 2026-12-22T02:27:11.535798+00:00 | ariel |
| HITL-876244BA | add_to_library | AWAITING_HUMAN_APPROVAL | ["giant-steps-1960"] | 2026-12-22T02:28:11.283628+00:00 | NULL | NULL |

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 9 | 9 | 0 |

- ✅ 0 filas modificadas en `personal_library`

```http
POST /cowork/approve
X-Listener-Id: nicolas

{
  "proposal_id": "HITL-876244BA",
  "approved": true,
  "reviewed_by": "nicolas"
}
```

Respuesta: `HTTP 403`

```json
{
  "detail": {
    "reason": "forbidden_listener",
    "message": "Esa Propuesta es de otro Oyente: solo su dueño puede aprobarla o cancelarla.",
    "trace_id": "19cab898-4cec-4760-b0f5-7ac728c797ae"
  }
}
```

- ✅ La aprobación de `nicolas` se rechaza

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-876244BA';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-876244BA | add_to_library | AWAITING_HUMAN_APPROVAL | NULL | NULL |

- ✅ La Propuesta sigue pendiente

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
SELECT xmin::text AS row_version, proposals.* FROM proposals;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 9 | 9 | 0 |
| `proposals` | 2 | 2 | 0 |

- ✅ 0 filas modificadas en `personal_library`
- ✅ 0 filas modificadas en `proposals`

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-876244BA",
  "approved": false,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "CANCELLED_BY_HUMAN",
  "proposal_id": "HITL-876244BA",
  "trace_id": "19cab898-4cec-4760-b0f5-7ac728c797ae"
}
```

- ✅ La cancelación responde `200`
- ✅ La respuesta es `CANCELLED_BY_HUMAN`

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-876244BA';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-876244BA | add_to_library | CANCELLED_BY_HUMAN | ariel | 2026-12-22T02:28:14.428477+00:00 |

- ✅ En la base, la Propuesta quedó `CANCELLED_BY_HUMAN`
- ✅ La resolvió `ariel`

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 9 | 9 | 0 |

- ✅ 0 filas modificadas en `personal_library`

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
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T02:27:11.535798Z",
      "proposal_id": "HITL-88A5D256"
    }
  }
}
```

- ✅ `GET /api/library` responde `200`
- ✅ `GET /api/library` responde lo mismo que antes del pedido

## 3. Baja aprobada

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
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T02:27:11.535798Z",
      "proposal_id": "HITL-88A5D256"
    }
  }
}
```

- ✅ `GET /api/library` responde `200`

```http
POST /cowork/intent
X-Listener-Id: ariel

{
  "selected_ids": [
    "a-love-supreme-1965"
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
    "proposal_id": "HITL-9A234B8B",
    "status": "AWAITING_HUMAN_APPROVAL",
    "human_summary": "Quitar A Love Supreme de tu Biblioteca personal.",
    "diffs": [
      {
        "id": "a-love-supreme-1965",
        "field": "in_personal_library",
        "current_value": true,
        "proposed_value": false,
        "album": {
          "title": "A Love Supreme",
          "artist": "John Coltrane"
        }
      }
    ],
    "json_patch": [
      {
        "op": "remove",
        "path": "/library/a-love-supreme-1965"
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "cac9c2b4-f96a-48c4-8f9b-31ad573fd004",
  "skill": "remove_from_library"
}
```

- ✅ El pedido responde `200`
- ✅ La respuesta es una Propuesta
- ✅ Se muestra como tarjeta de diff
- ✅ La Propuesta espera la aprobación
- ✅ El diff muestra solo `a-love-supreme-1965`, de `true` a `false`
- ✅ El JSON Patch trae solo ese cambio, con `op: remove`

**Antes de decidir, la Biblioteca personal sigue igual**

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| a-love-supreme-1965 | HITL-88A5D256 | 2026-12-22T02:27:11.535798+00:00 |
| folk-singer-1964 | NULL | 2026-12-22T02:26:16.387244+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T02:26:16.387244+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-88A5D256 | add_to_library | COMMITTED | ["a-love-supreme-1965"] | 2026-12-22T02:27:10.37431+00:00 | 2026-12-22T02:27:11.535798+00:00 | ariel |
| HITL-876244BA | add_to_library | CANCELLED_BY_HUMAN | ["giant-steps-1960"] | 2026-12-22T02:28:11.283628+00:00 | 2026-12-22T02:28:14.428477+00:00 | ariel |
| HITL-9A234B8B | remove_from_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T02:29:12.182492+00:00 | NULL | NULL |

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 9 | 9 | 0 |

- ✅ 0 filas modificadas en `personal_library`

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-9A234B8B",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "COMMITTED",
  "proposal_id": "HITL-9A234B8B",
  "trace_id": "cac9c2b4-f96a-48c4-8f9b-31ad573fd004",
  "json_patch": [
    {
      "op": "remove",
      "path": "/library/a-love-supreme-1965"
    }
  ]
}
```

- ✅ La aprobación responde `200`
- ✅ El cambio quedó aplicado
- ✅ Se aplicó el mismo JSON Patch que mostró la Propuesta, salvo `added_at`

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
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    }
  }
}
```

- ✅ `GET /api/library` responde `200`

**La Biblioteca personal anterior con el JSON Patch de `COMMITTED` aplicado (`jsonpatch.apply_patch`)**

```json
{
  "library": {
    "folk-singer-1964": {
      "title": "Folk Singer",
      "artist": "Muddy Waters",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:26:16.387244Z",
      "proposal_id": null
    }
  }
}
```

- ✅ Da exactamente el `GET /api/library` posterior

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-9A234B8B';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-9A234B8B | remove_from_library | COMMITTED | ariel | 2026-12-22T02:29:13.279308+00:00 |

- ✅ En la base, la Propuesta quedó `COMMITTED`
- ✅ La resolvió `ariel`

```sql
SELECT listener_id, album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel' AND album_id = 'a-love-supreme-1965';
```

(0 filas)

- ✅ La fila de `a-love-supreme-1965` ya no está

## 4. Una Propuesta resuelta no se aplica dos veces

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-88A5D256",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 409`

```json
{
  "detail": {
    "reason": "proposal_already_resolved",
    "message": "Esa Propuesta ya estaba resuelta: no se cambió nada más. En Mi Biblioteca ves cómo quedó.",
    "trace_id": "ddcc251b-4296-404c-a364-a5d399bcf3c5"
  }
}
```

- ✅ Repetir la aprobación del paso 1 se rechaza

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
SELECT xmin::text AS row_version, proposals.* FROM proposals;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |
| `proposals` | 3 | 3 | 0 |

- ✅ 0 filas modificadas en `personal_library`
- ✅ 0 filas modificadas en `proposals`

## Veredicto: APROBADA

Se cumplieron las 55 verificaciones.

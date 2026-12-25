# PRUEBA 3 — Freno HITL, diff exacto y JSON Patch

> Lo generó `scripts/proof_3_hitl_diff_patch.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 25/12/2026 15:46:37 (UTC-0300)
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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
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
    "proposal_id": "HITL-D9C23220",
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
          "proposal_id": "HITL-D9C23220"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "6f0a0e72-b807-4c4b-aa91-72c94f59ba92",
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
| folk-singer-1964 | NULL | 2026-12-25T18:46:39.791919+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:46:39.791919+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-D9C23220 | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-25T18:47:34.188386+00:00 | NULL | NULL |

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
  "proposal_id": "HITL-D9C23220",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "COMMITTED",
  "proposal_id": "HITL-D9C23220",
  "trace_id": "6f0a0e72-b807-4c4b-aa91-72c94f59ba92",
  "json_patch": [
    {
      "op": "add",
      "path": "/library/a-love-supreme-1965",
      "value": {
        "title": "A Love Supreme",
        "artist": "John Coltrane",
        "added_at": "2026-12-25T18:47:35.267523Z",
        "proposal_id": "HITL-D9C23220"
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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-25T18:47:35.267523Z",
      "proposal_id": "HITL-D9C23220"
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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-25T18:47:35.267523Z",
      "proposal_id": "HITL-D9C23220"
    }
  }
}
```

- ✅ Da exactamente el `GET /api/library` posterior

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-D9C23220';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-D9C23220 | add_to_library | COMMITTED | ariel | 2026-12-25T18:47:35.267523+00:00 |

- ✅ En la base, la Propuesta quedó `COMMITTED`
- ✅ La resolvió `ariel`

```sql
SELECT listener_id, album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel' AND album_id = 'a-love-supreme-1965';
```

| listener_id | album_id | proposal_id | added_at |
| --- | --- | --- | --- |
| ariel | a-love-supreme-1965 | HITL-D9C23220 | 2026-12-25T18:47:35.267523+00:00 |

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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-25T18:47:35.267523Z",
      "proposal_id": "HITL-D9C23220"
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
    "proposal_id": "HITL-F96B8141",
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
          "proposal_id": "HITL-F96B8141"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "0f52a489-9c1b-44b1-b052-b0e00c82ff2e",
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
| a-love-supreme-1965 | HITL-D9C23220 | 2026-12-25T18:47:35.267523+00:00 |
| folk-singer-1964 | NULL | 2026-12-25T18:46:39.791919+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:46:39.791919+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-D9C23220 | add_to_library | COMMITTED | ["a-love-supreme-1965"] | 2026-12-25T18:47:34.188386+00:00 | 2026-12-25T18:47:35.267523+00:00 | ariel |
| HITL-F96B8141 | add_to_library | AWAITING_HUMAN_APPROVAL | ["giant-steps-1960"] | 2026-12-25T18:48:35.15944+00:00 | NULL | NULL |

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
  "proposal_id": "HITL-F96B8141",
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
    "trace_id": "0f52a489-9c1b-44b1-b052-b0e00c82ff2e"
  }
}
```

- ✅ La aprobación de `nicolas` se rechaza

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-F96B8141';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-F96B8141 | add_to_library | AWAITING_HUMAN_APPROVAL | NULL | NULL |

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
  "proposal_id": "HITL-F96B8141",
  "approved": false,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "CANCELLED_BY_HUMAN",
  "proposal_id": "HITL-F96B8141",
  "trace_id": "0f52a489-9c1b-44b1-b052-b0e00c82ff2e"
}
```

- ✅ La cancelación responde `200`
- ✅ La respuesta es `CANCELLED_BY_HUMAN`

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-F96B8141';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-F96B8141 | add_to_library | CANCELLED_BY_HUMAN | ariel | 2026-12-25T18:48:38.159591+00:00 |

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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-25T18:47:35.267523Z",
      "proposal_id": "HITL-D9C23220"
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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-25T18:47:35.267523Z",
      "proposal_id": "HITL-D9C23220"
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
    "proposal_id": "HITL-30BE9213",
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
  "trace_id": "0de77fcd-2d1d-4129-8638-e77c56a0296e",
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
| a-love-supreme-1965 | HITL-D9C23220 | 2026-12-25T18:47:35.267523+00:00 |
| folk-singer-1964 | NULL | 2026-12-25T18:46:39.791919+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:46:39.791919+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-D9C23220 | add_to_library | COMMITTED | ["a-love-supreme-1965"] | 2026-12-25T18:47:34.188386+00:00 | 2026-12-25T18:47:35.267523+00:00 | ariel |
| HITL-F96B8141 | add_to_library | CANCELLED_BY_HUMAN | ["giant-steps-1960"] | 2026-12-25T18:48:35.15944+00:00 | 2026-12-25T18:48:38.159591+00:00 | ariel |
| HITL-30BE9213 | remove_from_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-25T18:49:36.014305+00:00 | NULL | NULL |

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
  "proposal_id": "HITL-30BE9213",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "COMMITTED",
  "proposal_id": "HITL-30BE9213",
  "trace_id": "0de77fcd-2d1d-4129-8638-e77c56a0296e",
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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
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
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:46:39.791919Z",
      "proposal_id": null
    }
  }
}
```

- ✅ Da exactamente el `GET /api/library` posterior

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-30BE9213';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-30BE9213 | remove_from_library | COMMITTED | ariel | 2026-12-25T18:49:37.089951+00:00 |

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
  "proposal_id": "HITL-D9C23220",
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
    "trace_id": "6f0a0e72-b807-4c4b-aa91-72c94f59ba92"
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

## Claves en lo que contestaron los servicios

- ✅ Ninguna respuesta ni fila de la base traía una clave. Se busca antes de ocultarlas

## Veredicto: APROBADA

Se cumplieron las 56 verificaciones.

# PRUEBA 3 — Freno HITL, diff exacto y JSON Patch

> Lo generó `scripts/proof_3_hitl_diff_patch.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 22/12/2026 00:12:01 (UTC-0300)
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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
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
    "proposal_id": "HITL-8A108FA9",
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
          "proposal_id": "HITL-8A108FA9"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "23743f6c-1f2f-45e2-b7ec-75662107a4f4",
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
| folk-singer-1964 | NULL | 2026-12-22T03:12:03.51229+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:12:03.51229+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-8A108FA9 | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T03:12:57.81578+00:00 | NULL | NULL |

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
  "proposal_id": "HITL-8A108FA9",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "COMMITTED",
  "proposal_id": "HITL-8A108FA9",
  "trace_id": "23743f6c-1f2f-45e2-b7ec-75662107a4f4",
  "json_patch": [
    {
      "op": "add",
      "path": "/library/a-love-supreme-1965",
      "value": {
        "title": "A Love Supreme",
        "artist": "John Coltrane",
        "added_at": "2026-12-22T03:12:58.879338Z",
        "proposal_id": "HITL-8A108FA9"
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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T03:12:58.879338Z",
      "proposal_id": "HITL-8A108FA9"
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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T03:12:58.879338Z",
      "proposal_id": "HITL-8A108FA9"
    }
  }
}
```

- ✅ Da exactamente el `GET /api/library` posterior

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-8A108FA9';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-8A108FA9 | add_to_library | COMMITTED | ariel | 2026-12-22T03:12:58.879338+00:00 |

- ✅ En la base, la Propuesta quedó `COMMITTED`
- ✅ La resolvió `ariel`

```sql
SELECT listener_id, album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel' AND album_id = 'a-love-supreme-1965';
```

| listener_id | album_id | proposal_id | added_at |
| --- | --- | --- | --- |
| ariel | a-love-supreme-1965 | HITL-8A108FA9 | 2026-12-22T03:12:58.879338+00:00 |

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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T03:12:58.879338Z",
      "proposal_id": "HITL-8A108FA9"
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
    "proposal_id": "HITL-A0FD5BF8",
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
          "proposal_id": "HITL-A0FD5BF8"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "9cace827-8a5d-4732-a426-5514ec08f737",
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
| a-love-supreme-1965 | HITL-8A108FA9 | 2026-12-22T03:12:58.879338+00:00 |
| folk-singer-1964 | NULL | 2026-12-22T03:12:03.51229+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:12:03.51229+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-8A108FA9 | add_to_library | COMMITTED | ["a-love-supreme-1965"] | 2026-12-22T03:12:57.81578+00:00 | 2026-12-22T03:12:58.879338+00:00 | ariel |
| HITL-A0FD5BF8 | add_to_library | AWAITING_HUMAN_APPROVAL | ["giant-steps-1960"] | 2026-12-22T03:13:58.721631+00:00 | NULL | NULL |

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
  "proposal_id": "HITL-A0FD5BF8",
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
    "trace_id": "9cace827-8a5d-4732-a426-5514ec08f737"
  }
}
```

- ✅ La aprobación de `nicolas` se rechaza

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-A0FD5BF8';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-A0FD5BF8 | add_to_library | AWAITING_HUMAN_APPROVAL | NULL | NULL |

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
  "proposal_id": "HITL-A0FD5BF8",
  "approved": false,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "CANCELLED_BY_HUMAN",
  "proposal_id": "HITL-A0FD5BF8",
  "trace_id": "9cace827-8a5d-4732-a426-5514ec08f737"
}
```

- ✅ La cancelación responde `200`
- ✅ La respuesta es `CANCELLED_BY_HUMAN`

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-A0FD5BF8';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-A0FD5BF8 | add_to_library | CANCELLED_BY_HUMAN | ariel | 2026-12-22T03:14:01.67553+00:00 |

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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T03:12:58.879338Z",
      "proposal_id": "HITL-8A108FA9"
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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "a-love-supreme-1965": {
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "added_at": "2026-12-22T03:12:58.879338Z",
      "proposal_id": "HITL-8A108FA9"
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
    "proposal_id": "HITL-F4833086",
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
  "trace_id": "9e2c5eb2-301f-4a9e-bba2-e42654f9fb16",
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
| a-love-supreme-1965 | HITL-8A108FA9 | 2026-12-22T03:12:58.879338+00:00 |
| folk-singer-1964 | NULL | 2026-12-22T03:12:03.51229+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:12:03.51229+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-8A108FA9 | add_to_library | COMMITTED | ["a-love-supreme-1965"] | 2026-12-22T03:12:57.81578+00:00 | 2026-12-22T03:12:58.879338+00:00 | ariel |
| HITL-A0FD5BF8 | add_to_library | CANCELLED_BY_HUMAN | ["giant-steps-1960"] | 2026-12-22T03:13:58.721631+00:00 | 2026-12-22T03:14:01.67553+00:00 | ariel |
| HITL-F4833086 | remove_from_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T03:14:59.54728+00:00 | NULL | NULL |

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
  "proposal_id": "HITL-F4833086",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "COMMITTED",
  "proposal_id": "HITL-F4833086",
  "trace_id": "9e2c5eb2-301f-4a9e-bba2-e42654f9fb16",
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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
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
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:12:03.512290Z",
      "proposal_id": null
    }
  }
}
```

- ✅ Da exactamente el `GET /api/library` posterior

```sql
SELECT id, operation_type, status, reviewed_by, resolved_at
FROM proposals
WHERE id = 'HITL-F4833086';
```

| id | operation_type | status | reviewed_by | resolved_at |
| --- | --- | --- | --- | --- |
| HITL-F4833086 | remove_from_library | COMMITTED | ariel | 2026-12-22T03:15:00.620466+00:00 |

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
  "proposal_id": "HITL-8A108FA9",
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
    "trace_id": "23743f6c-1f2f-45e2-b7ec-75662107a4f4"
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

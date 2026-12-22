# PRUEBA 1 — Cero Botones ciegos y apagado del MCP

> Lo generó `scripts/proof_1_zero_blind_buttons.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 21/12/2026 23:23:02 (UTC-0300)
- **Veredicto:** **APROBADA**

## Escrituras de la Entrega 1 y su destino en la Entrega 2

La Entrega 1 fue un diseño, sin código: la segunda columna dice cómo iba a funcionar cada escritura.

| Escritura | En la Entrega 1 | En la Entrega 2 | Con el MCP apagado |
|---|---|---|---|
| Agregar a la Biblioteca personal | **Botón ciego**: alta inmediata, sin pasar por el agente | **Construida.** `POST /cowork/intent` → skill `add_to_library` → Propuesta con diff → aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |
| Quitar de la Biblioteca personal | Implícita en la «biblioteca personal editable» | **Construida.** `POST /cowork/intent` → skill `remove_from_library` → Propuesta con diff → aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |
| Corregir preferencias (de inferida a declarada) | Corrección manual del Oyente | **Solo diseñada:** Propuesta con aprobación. El prototipo no guarda preferencias | No existe ningún endpoint que la haga |
| Resolver discrepancias entre fuentes | Rectificación de los datos del catálogo | **Solo diseñada:** Propuesta con aprobación. El Catálogo semilla no cambia mientras la aplicación corre | No existe ningún endpoint que la haga |
| Publicar en el catálogo compartido | Los validadores automáticos de la ingesta publicaban sin pasar por el agente | **Eliminada:** el Catálogo semilla se carga una sola vez, al instalar | No existe ningún endpoint que la haga |

Lo que respondió cada pedido en esta corrida está en los pasos 2 y 3.

## Preparación

Se reiniciaron la Biblioteca personal y las Propuestas de `ariel`. No se tocó a otros Oyentes ni se borró `audit_log`.

## 1. Con el MCP encendido, el agente prepara una Propuesta

```http
GET /api/agent-status
```

Respuesta: `HTTP 200`

```json
{
  "mcp_enabled": true
}
```

- ✅ El agente figura encendido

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
    "proposal_id": "HITL-F2ECA9EC",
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
          "proposal_id": "HITL-F2ECA9EC"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "1441bba5-124b-4d8b-a4d9-711d20e17ba3",
  "skill": "add_to_library"
}
```

- ✅ El pedido de agregar responde `200`
- ✅ La respuesta es una Propuesta
- ✅ La Propuesta espera la aprobación

**Estado de la base antes de apagar el MCP**

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| folk-singer-1964 | NULL | 2026-12-22T02:23:04.389758+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T02:23:04.389758+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-F2ECA9EC | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T02:23:06.2821+00:00 | NULL | NULL |

## 2. MCP detenido: `docker compose stop mcp`

```bash
docker compose stop mcp
```

```http
GET /api/agent-status
```

Respuesta: `HTTP 200`

```json
{
  "mcp_enabled": false
}
```

- ✅ El agente figura apagado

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
      "added_at": "2026-12-22T02:23:04.389758Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:23:04.389758Z",
      "proposal_id": null
    }
  }
}
```

- ✅ `GET /api/library` sigue respondiendo

```http
GET /api/albums
X-Listener-Id: ariel
```

Respuesta: `HTTP 200`

```json
{
  "albums": [
    {
      "id": "blue-train-1957",
      "title": "Blue Train",
      "artist": "John Coltrane",
      "year": 1957,
      "label": "Blue Note",
      "family": "jazz",
      "styles": [
        "Hard bop",
        "Jazz-blues"
      ],
      "in_personal_library": false
    },
    {
      "id": "brilliant-corners-1957",
      "title": "Brilliant Corners",
      "artist": "Thelonious Monk",
      "year": 1957,
      "label": "Riverside",
      "family": "jazz",
      "styles": [
        "Hard bop"
      ],
      "in_personal_library": false
    },
    {
      "id": "milestones-1958",
      "title": "Milestones",
… (recortado en el reporte: 229 líneas más)
```

- ✅ `GET /api/albums` sigue respondiendo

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

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "c291d1f6-7f25-469a-98f0-50e2984c52ab"
  }
}
```

- ✅ El pedido de recomendar queda bloqueado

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

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "df16d57c-f934-4828-b272-de8bd8c7b301"
  }
}
```

- ✅ El pedido de agregar queda bloqueado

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

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "76ec65f8-3190-43c4-b1a4-9f569d5c9d9a"
  }
}
```

- ✅ El pedido de quitar queda bloqueado

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-F2ECA9EC",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "1a5eac87-0e48-45be-ac62-1214618b5e98"
  }
}
```

- ✅ La aprobación de la Propuesta pendiente queda bloqueada

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| folk-singer-1964 | NULL | 2026-12-22T02:23:04.389758+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T02:23:04.389758+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-F2ECA9EC | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T02:23:06.2821+00:00 | NULL | NULL |

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
SELECT xmin::text AS row_version, proposals.* FROM proposals;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |
| `proposals` | 1 | 1 | 0 |

- ✅ 0 filas modificadas en `personal_library`
- ✅ 0 filas modificadas en `proposals`

## 3. MCP vivo pero apagado: `MCP_ENABLED=false`

```bash
MCP_ENABLED=false docker compose up -d --force-recreate --no-deps mcp
```

`/health` de `mcp` responde `503`.

```http
GET /api/agent-status
```

Respuesta: `HTTP 200`

```json
{
  "mcp_enabled": false
}
```

- ✅ El agente figura apagado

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
      "added_at": "2026-12-22T02:23:04.389758Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T02:23:04.389758Z",
      "proposal_id": null
    }
  }
}
```

- ✅ `GET /api/library` sigue respondiendo

```http
GET /api/albums
X-Listener-Id: ariel
```

Respuesta: `HTTP 200`

```json
{
  "albums": [
    {
      "id": "blue-train-1957",
      "title": "Blue Train",
      "artist": "John Coltrane",
      "year": 1957,
      "label": "Blue Note",
      "family": "jazz",
      "styles": [
        "Hard bop",
        "Jazz-blues"
      ],
      "in_personal_library": false
    },
    {
      "id": "brilliant-corners-1957",
      "title": "Brilliant Corners",
      "artist": "Thelonious Monk",
      "year": 1957,
      "label": "Riverside",
      "family": "jazz",
      "styles": [
        "Hard bop"
      ],
      "in_personal_library": false
    },
    {
      "id": "milestones-1958",
      "title": "Milestones",
… (recortado en el reporte: 229 líneas más)
```

- ✅ `GET /api/albums` sigue respondiendo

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

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "f4a3461b-e373-4b7b-abc4-5c09092d33c4"
  }
}
```

- ✅ El pedido de recomendar queda bloqueado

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

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "46d5594c-0349-431e-a928-b2a0e99aa102"
  }
}
```

- ✅ El pedido de agregar queda bloqueado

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

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "1a5a40e7-184d-45c0-84cd-d6b9ded2a322"
  }
}
```

- ✅ El pedido de quitar queda bloqueado

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-F2ECA9EC",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 503`

```json
{
  "detail": {
    "reason": "mcp_disabled",
    "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.",
    "trace_id": "f1ba3517-b2a5-4064-8bb2-e4882532b09c"
  }
}
```

- ✅ La aprobación de la Propuesta pendiente queda bloqueada

**MCP Tool `cancel_proposal`**, llamada directo al servidor MCP: rechazada con «El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.»

```json
{
  "proposal_id": "HITL-F2ECA9EC",
  "reviewed_by": "ariel"
}
```

- ✅ El servidor MCP rechaza una Tool llamada sin pasar por la API

```http
POST /api/library
X-Listener-Id: ariel

{
  "album_id": "a-love-supreme-1965"
}
```

Respuesta: `HTTP 405`

```json
{
  "detail": "Method Not Allowed"
}
```

- ✅ No existe `POST /api/library`

```http
DELETE /api/library
X-Listener-Id: ariel
```

Respuesta: `HTTP 405`

```json
{
  "detail": "Method Not Allowed"
}
```

- ✅ No existe `DELETE /api/library`

```http
DELETE /api/library/folk-singer-1964
X-Listener-Id: ariel
```

Respuesta: `HTTP 404`

```json
{
  "detail": "Not Found"
}
```

- ✅ No existe `DELETE /api/library/folk-singer-1964`

`psql`: Biblioteca personal y Propuestas de `ariel`

```sql
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = 'ariel'
ORDER BY album_id;
```

| album_id | proposal_id | added_at |
| --- | --- | --- |
| folk-singer-1964 | NULL | 2026-12-22T02:23:04.389758+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T02:23:04.389758+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-F2ECA9EC | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T02:23:06.2821+00:00 | NULL | NULL |

`psql`: todas las filas, de todos los Oyentes, antes y después

```sql
SELECT xmin::text AS row_version, personal_library.* FROM personal_library;
SELECT xmin::text AS row_version, proposals.* FROM proposals;
```

| tabla | filas antes | filas después | filas modificadas |
| --- | --- | --- | --- |
| `personal_library` | 8 | 8 | 0 |
| `proposals` | 1 | 1 | 0 |

- ✅ 0 filas modificadas en `personal_library`
- ✅ 0 filas modificadas en `proposals`

## Restauración de los servicios

```bash
docker compose up -d --force-recreate --no-deps mcp
```

```http
GET /api/agent-status
```

Respuesta: `HTTP 200`

```json
{
  "mcp_enabled": true
}
```

- ✅ El agente quedó encendido

## Veredicto: APROBADA

Se cumplieron las 27 verificaciones.

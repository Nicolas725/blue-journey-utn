# PRUEBA 1 — Cero Botones ciegos y apagado del MCP

> Lo generó `scripts/proof_1_zero_blind_buttons.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 22/12/2026 00:08:49 (UTC-0300)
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
    "proposal_id": "HITL-5AED6D2A",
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
          "proposal_id": "HITL-5AED6D2A"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "ce6e7174-66ae-463f-8d6a-1de0950e14da",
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
| folk-singer-1964 | NULL | 2026-12-22T03:08:51.623038+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:08:51.623038+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-5AED6D2A | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T03:08:53.456913+00:00 | NULL | NULL |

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
      "added_at": "2026-12-22T03:08:51.623038Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:08:51.623038Z",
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
    "trace_id": "dd98b50b-c629-4a99-8944-061c210a56be"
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
    "trace_id": "0f776f60-37c5-4ffb-bfb8-cc75990d9dff"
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
    "trace_id": "afd8606d-a36d-4a02-8070-535fdcd9beba"
  }
}
```

- ✅ El pedido de quitar queda bloqueado

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-5AED6D2A",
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
    "trace_id": "9d72e3a7-f4e0-4a9d-abf7-c4556029c2c1"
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
| folk-singer-1964 | NULL | 2026-12-22T03:08:51.623038+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:08:51.623038+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-5AED6D2A | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T03:08:53.456913+00:00 | NULL | NULL |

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
      "added_at": "2026-12-22T03:08:51.623038Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-22T03:08:51.623038Z",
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
    "trace_id": "37554a6d-fd4c-46d2-a3cf-83518e6579c7"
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
    "trace_id": "0dfd0e16-e76a-4768-b3b7-d4693a691ab3"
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
    "trace_id": "35ef43bd-c548-4e00-8104-6db643da55b4"
  }
}
```

- ✅ El pedido de quitar queda bloqueado

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-5AED6D2A",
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
    "trace_id": "7177edb3-1c52-40ed-9e61-da3c97996418"
  }
}
```

- ✅ La aprobación de la Propuesta pendiente queda bloqueada

**MCP Tool `cancel_proposal`**, llamada directo al servidor MCP: rechazada con «El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.»

```json
{
  "proposal_id": "HITL-5AED6D2A",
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
| folk-singer-1964 | NULL | 2026-12-22T03:08:51.623038+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-22T03:08:51.623038+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-5AED6D2A | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-22T03:08:53.456913+00:00 | NULL | NULL |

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

## Claves en lo que contestaron los servicios

- ✅ Ninguna respuesta ni fila de la base traía una clave. Se busca antes de ocultarlas

## Veredicto: APROBADA

Se cumplieron las 28 verificaciones.

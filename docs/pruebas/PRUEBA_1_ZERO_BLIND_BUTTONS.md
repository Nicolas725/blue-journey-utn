# PRUEBA 1 — Cero Botones ciegos y apagado del MCP

> Lo generó `scripts/proof_1_zero_blind_buttons.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 25/12/2026 15:43:25 (UTC-0300)
- **Veredicto:** **APROBADA**

## Escrituras de la Entrega 1 y su destino en la Entrega 2

La Entrega 1 fue un diseño, sin código: la segunda columna dice cómo iba a funcionar cada escritura.

| Escritura | En la Entrega 1 | En la Entrega 2 | Con el MCP apagado |
|---|---|---|---|
| Agregar a la Biblioteca personal | **Botón ciego**: alta inmediata, sin pasar por el agente | **Construida.** `POST /cowork/intent` → skill `add_to_library` → Propuesta con diff → aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |
| Quitar de la Biblioteca personal | Implícita en la «biblioteca personal editable» | **Construida.** `POST /cowork/intent` → skill `remove_from_library` → Propuesta con diff → aprobación del Oyente → MCP Tool → JSON Patch | Tiene que responder `503 mcp_disabled` |

Corregir preferencias, resolver discrepancias y publicar en el catálogo, que también estaban en la Entrega 1, quedan fuera del alcance. El Catálogo semilla se carga con un script de instalación, que se puede repetir, y no cambia mientras se usa la aplicación.

El paso 1 comprueba que ninguna otra ruta acepta cambios. Lo que respondió cada pedido con el MCP apagado está en los pasos 3 y 4.

## Preparación

Se reiniciaron la Biblioteca personal y las Propuestas de `ariel`. No se tocó a otros Oyentes ni se borró `audit_log`.

## 1. Solo las operaciones del agente aceptan cambios

```http
GET /openapi.json
```

Respuesta: `HTTP 200`

```json
{
  "openapi": "3.1.0",
  "info": {
    "title": "Blue Journey",
    "version": "0.1.0"
  },
  "paths": {
    "/api/listeners": {
      "get": {
        "summary": "List Listeners",
… (recortado en el reporte: 1164 líneas más)
```

- ✅ La API publica sus rutas

Rutas que no son `GET`: `POST /cowork/approve`, `POST /cowork/intent`

Los dos simuladores de proveedores que fallan (`POST /mock-llm/…` y `POST /mock-slow/…`) no figuran en `/openapi.json`. Existen solo con `DEMO_MODE=1` y no escriben datos.

- ✅ Las únicas rutas que no son `GET` son las de `/cowork/*`

`psql`: permisos de `bj_api`, el rol con el que se conecta la API, en las tablas de dominio

```sql
SELECT t.table_name AS tabla, string_agg(p.permiso, ', ' ORDER BY p.orden) AS permisos
FROM information_schema.tables AS t
CROSS JOIN unnest(ARRAY['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE', 'REFERENCES', 'TRIGGER'])
    WITH ORDINALITY AS p (permiso, orden)
WHERE t.table_schema = 'public'
    AND CASE WHEN p.permiso IN ('DELETE', 'TRUNCATE', 'TRIGGER')
        THEN has_table_privilege('bj_api', format('%I.%I', t.table_schema, t.table_name), p.permiso)
        ELSE has_any_column_privilege('bj_api', format('%I.%I', t.table_schema, t.table_name), p.permiso)
    END
GROUP BY t.table_name
ORDER BY t.table_name;
```

| tabla | permisos |
| --- | --- |
| album_musicians | SELECT |
| album_relations | SELECT |
| album_styles | SELECT |
| albums | SELECT |
| audit_log | SELECT |
| listeners | SELECT |
| musicians | SELECT |
| personal_library | SELECT |
| proposals | SELECT |
| styles | SELECT |

- ✅ `bj_api` puede leer las tablas de dominio
- ✅ `bj_api` solo puede leer las tablas de dominio

## 2. Con el MCP encendido, el agente prepara una Propuesta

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
    "proposal_id": "HITL-EF3ED3EB",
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
          "proposal_id": "HITL-EF3ED3EB"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "c771cc9b-4d9a-43ba-9385-3b07e1efe30b",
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
| folk-singer-1964 | NULL | 2026-12-25T18:43:27.672212+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:43:27.672212+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-EF3ED3EB | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-25T18:43:30.093663+00:00 | NULL | NULL |

## 3. MCP detenido: `docker compose stop mcp`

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
      "added_at": "2026-12-25T18:43:27.672212Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:43:27.672212Z",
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
    "trace_id": "4847d422-b48e-4b68-b233-3732b30903da"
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
    "trace_id": "08de73d8-2072-491a-9bd4-717316bc650b"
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
    "trace_id": "dc3d4683-2475-4f7e-ad10-b856a52f3d1b"
  }
}
```

- ✅ El pedido de quitar queda bloqueado

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-EF3ED3EB",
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
    "trace_id": "1a670e34-07a3-4e58-bff1-91051997c1d5"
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
| folk-singer-1964 | NULL | 2026-12-25T18:43:27.672212+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:43:27.672212+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-EF3ED3EB | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-25T18:43:30.093663+00:00 | NULL | NULL |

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

## 4. MCP vivo pero apagado: `MCP_ENABLED=false`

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
      "added_at": "2026-12-25T18:43:27.672212Z",
      "proposal_id": null
    },
    "kind-of-blue-1959": {
      "title": "Kind of Blue",
      "artist": "Miles Davis",
      "added_at": "2026-12-25T18:43:27.672212Z",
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
    "trace_id": "cabbafe8-a601-4a43-831a-ac0ef9d42432"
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
    "trace_id": "070bbfb4-1a3a-465e-ac4d-218f11663e36"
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
    "trace_id": "47afd739-30ae-4f4d-8de2-695884de351a"
  }
}
```

- ✅ El pedido de quitar queda bloqueado

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-EF3ED3EB",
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
    "trace_id": "abfc4d67-cae9-431e-8b24-f821e6b1fe7a"
  }
}
```

- ✅ La aprobación de la Propuesta pendiente queda bloqueada

**MCP Tool `cancel_proposal`**, llamada directo al servidor MCP: rechazada con «El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.»

```json
{
  "proposal_id": "HITL-EF3ED3EB",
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
| folk-singer-1964 | NULL | 2026-12-25T18:43:27.672212+00:00 |
| kind-of-blue-1959 | NULL | 2026-12-25T18:43:27.672212+00:00 |

```sql
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = 'ariel'
ORDER BY created_at;
```

| id | operation_type | status | proposed_payload | created_at | resolved_at | reviewed_by |
| --- | --- | --- | --- | --- | --- | --- |
| HITL-EF3ED3EB | add_to_library | AWAITING_HUMAN_APPROVAL | ["a-love-supreme-1965"] | 2026-12-25T18:43:30.093663+00:00 | NULL | NULL |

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

Se cumplieron las 32 verificaciones.

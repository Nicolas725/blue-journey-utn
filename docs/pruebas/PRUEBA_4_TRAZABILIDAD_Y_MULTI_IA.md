# PRUEBA 4 — Trazabilidad de punta a punta, varios proveedores LLM y ninguna clave expuesta

> Lo generó `scripts/proof_4_traceability_fallback.py` contra los servicios reales. No se edita a mano.

- **Fecha y hora:** 21/12/2026 23:29:15 (UTC-0300)
- **Veredicto:** **APROBADA**

## Preparación

Se reiniciaron la Biblioteca personal y las Propuestas de `ariel`. No se tocó a otros Oyentes ni se borró `audit_log`.

## 1. Un proveedor responde `429`: el agente sigue con el siguiente

```bash
DEMO_MODE=1 FALLBACK_CHAIN=mock429,groq,openrouter,huggingface,ollama docker compose up -d --force-recreate --no-deps api
```

`/health` de `api` responde `200`.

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
  "trace_id": "d1e8edc0-0f25-45cf-a1d1-999293471314",
  "skill": "recommend_albums",
  "recommendations": [
    {
      "album_id": "a-love-supreme-1965",
      "title": "A Love Supreme",
      "artist": "John Coltrane",
      "explanation": "John Coltrane tocó el saxo tenor en Kind of Blue como acompañante (un músico que acompaña al líder). Seis años después, con el mismo enfoque modal, grabó A Love Supreme como líder, lo que lo hace una continuación natural de la exploración modal.",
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
      "explanation": "Jimmy Cobb y John Coltrane, que estuvieron en Kind of Blue, también tocaron en Giant Steps. El disco sigue la misma línea de colaboración de músicos que ya conociste, pero con un estilo más rápido y complejo.",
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
… (recortado en el reporte: 48 líneas más)
```

- ✅ El pedido de Recomendación responde `200`
- ✅ La respuesta trae Recomendaciones

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = 'd1e8edc0-0f25-45cf-a1d1-999293471314'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T02:30:12.848429+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 3}, "current_view": "album_detail", "human_intent": "recomendame discos parecidos a este", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-22T02:30:12.892459+00:00 | SKILL_LOADED | ariel | recommend_albums | NULL | NULL | NULL | {"skill_version": "1.1.0"} |
| 2026-12-22T02:30:13.069561+00:00 | LLM_FALLBACK | ariel | recommend_albums | NULL | NULL | NULL | {"cause": "rate_limit", "status": 429, "next_provider": "groq", "failed_provider": "mock429"} |
| 2026-12-22T02:30:13.884148+00:00 | RECOMMENDATIONS_DELIVERED | ariel | recommend_albums | NULL | NULL | NULL | {"album_ids": ["a-love-supreme-1965", "giant-steps-1960", "sunday-at-the-village-vanguard-1961"]} |

- ✅ Quedó registrada la rotación (`LLM_FALLBACK`)
- ✅ Se rotó de `mock429` a `groq`, y contestó `groq`
- ✅ Las Recomendaciones se entregaron bajo el mismo `trace_id`

## 2. No queda ningún proveedor: `503 llm_unavailable`

```bash
DEMO_MODE=1 FALLBACK_CHAIN=mock429 docker compose up -d --force-recreate --no-deps api
```

`/health` de `api` responde `200`.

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
    "reason": "llm_unavailable",
    "message": "El agente no pudo consultar al modelo de lenguaje. Probá de nuevo en un rato.",
    "trace_id": "43569b3a-771f-4702-b564-b787d7a0bb1c"
  }
}
```

- ✅ El pedido se corta sin inventar una respuesta

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = '43569b3a-771f-4702-b564-b787d7a0bb1c'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T02:30:21.232893+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 3}, "current_view": "album_detail", "human_intent": "recomendame discos parecidos a este", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-22T02:30:21.283413+00:00 | SKILL_LOADED | ariel | recommend_albums | NULL | NULL | NULL | {"skill_version": "1.1.0"} |
| 2026-12-22T02:30:21.464159+00:00 | LLM_UNAVAILABLE | ariel | recommend_albums | NULL | NULL | NULL | {"reason": "chain_exhausted", "attempts": [{"cause": "rate_limit", "status": 429, "provider": "mock429"}], "without_key": []} |

- ✅ La auditoría cierra la vuelta con `LLM_UNAVAILABLE`
- ✅ `LLM_UNAVAILABLE` dice qué pasó

## 3. El proveedor no contesta a tiempo: `503 time_limit`

```bash
DEMO_MODE=1 FALLBACK_CHAIN=mockslow TURN_TIMEOUT_SECONDS=2 docker compose up -d --force-recreate --no-deps api
```

`/health` de `api` responde `200`.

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
    "reason": "time_limit",
    "message": "El agente tardó demasiado y cortó la vuelta sin cambiar nada. Probá de nuevo.",
    "trace_id": "bd286f72-895e-4251-b838-a72e015d1e23"
  }
}
```

- ✅ La vuelta se corta al llegar al límite

```sql
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = 'bd286f72-895e-4251-b838-a72e015d1e23'
ORDER BY id;
```

| ts | stage | listener_id | skill | mcp_tool | proposal_id | reviewed_by | detail |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-22T02:30:28.87981+00:00 | INTENT_RECEIVED | ariel | NULL | NULL | NULL | NULL | {"constraints": {"max_recommendations": 3}, "current_view": "album_detail", "human_intent": "recomendame discos parecidos a este", "selected_ids": ["kind-of-blue-1959"]} |
| 2026-12-22T02:30:28.92563+00:00 | SKILL_LOADED | ariel | recommend_albums | NULL | NULL | NULL | {"skill_version": "1.1.0"} |
| 2026-12-22T02:30:30.625585+00:00 | HARD_STOP | ariel | NULL | NULL | NULL | NULL | {"limit": "TURN_TIMEOUT_SECONDS", "seconds": 2.0} |

- ✅ La auditoría cierra la vuelta con `HARD_STOP`
- ✅ `HARD_STOP` dice qué pasó

## Restauración de los servicios

```bash
docker compose up -d --force-recreate --no-deps api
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

## 4. Del pedido al cambio aplicado, con un solo `trace_id`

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
    "proposal_id": "HITL-AEBABB62",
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
          "proposal_id": "HITL-AEBABB62"
        }
      }
    ]
  },
  "response_type": "proposal",
  "trace_id": "06740104-d88f-44a4-a167-7bcad0e08a69",
  "skill": "add_to_library"
}
```

- ✅ El pedido de agregar responde `200`
- ✅ La respuesta es una Propuesta

```http
POST /cowork/approve
X-Listener-Id: ariel

{
  "proposal_id": "HITL-AEBABB62",
  "approved": true,
  "reviewed_by": "ariel"
}
```

Respuesta: `HTTP 200`

```json
{
  "status": "COMMITTED",
  "proposal_id": "HITL-AEBABB62",
  "trace_id": "06740104-d88f-44a4-a167-7bcad0e08a69",
  "json_patch": [
    {
      "op": "add",
      "path": "/library/a-love-supreme-1965",
      "value": {
        "title": "A Love Supreme",
        "artist": "John Coltrane",
        "added_at": "2026-12-22T02:31:15.428454Z",
        "proposal_id": "HITL-AEBABB62"
      }
    }
  ]
}
```

- ✅ La aprobación responde `200`
- ✅ El cambio quedó aplicado

```bash
uv run python scripts/export_audit_trace.py
```

```sql
SELECT count(*) AS rows FROM audit_log;
```

| rows |
| --- |
| 45 |

- ✅ El archivo tiene una línea por fila de `audit_log`
- ✅ Todas traen los campos del contrato
- ✅ Están en orden cronológico

**Las líneas de esta vuelta en `audit_trace.jsonl`**

```json
{
  "ts": "2026-12-22T02:31:14.525326Z",
  "trace_id": "06740104-d88f-44a4-a167-7bcad0e08a69",
  "stage": "INTENT_RECEIVED",
  "listener_id": "ariel",
  "skill": null,
  "skill_version": null,
  "mcp_tool": null,
  "proposal_id": null,
  "selected_ids": [
    "a-love-supreme-1965"
  ],
  "reviewed_by": null,
  "json_patch": null,
  "detail": {
    "constraints": {
      "max_recommendations": 5
    },
    "current_view": "catalog",
    "human_intent": "agregá los discos seleccionados a mi biblioteca"
  }
}
{
  "ts": "2026-12-22T02:31:14.577066Z",
  "trace_id": "06740104-d88f-44a4-a167-7bcad0e08a69",
  "stage": "SKILL_LOADED",
  "listener_id": "ariel",
  "skill": "add_to_library",
  "skill_version": "1.0.0",
  "mcp_tool": null,
  "proposal_id": null,
  "selected_ids": null,
  "reviewed_by": null,
  "json_patch": null,
  "detail": {}
}
{
  "ts": "2026-12-22T02:31:15.128047Z",
  "trace_id": "06740104-d88f-44a4-a167-7bcad0e08a69",
  "stage": "HITL_PROPOSAL_CREATED",
  "listener_id": "ariel",
  "skill": "add_to_library",
  "skill_version": "1.0.0",
  "mcp_tool": "propose_add_to_library",
  "proposal_id": "HITL-AEBABB62",
  "selected_ids": [
    "a-love-supreme-1965"
  ],
  "reviewed_by": null,
  "json_patch": [
    {
      "op": "add",
      "path": "/library/a-love-supreme-1965",
      "value": {
        "title": "A Love Supreme",
        "artist": "John Coltrane",
        "added_at": null,
        "proposal_id": "HITL-AEBABB62"
      }
    }
  ],
  "detail": {}
}
{
  "ts": "2026-12-22T02:31:15.430317Z",
  "trace_id": "06740104-d88f-44a4-a167-7bcad0e08a69",
  "stage": "HITL_APPROVED",
  "listener_id": "ariel",
  "skill": "add_to_library",
  "skill_version": null,
  "mcp_tool": "confirm_add_to_library",
  "proposal_id": "HITL-AEBABB62",
  "selected_ids": null,
  "reviewed_by": "ariel",
  "json_patch": null,
  "detail": {}
}
{
  "ts": "2026-12-22T02:31:15.432664Z",
  "trace_id": "06740104-d88f-44a4-a167-7bcad0e08a69",
  "stage": "MCP_TOOL_COMMITTED",
  "listener_id": "ariel",
  "skill": "add_to_library",
  "skill_version": "1.0.0",
  "mcp_tool": "confirm_add_to_library",
  "proposal_id": "HITL-AEBABB62",
  "selected_ids": [
    "a-love-supreme-1965"
  ],
  "reviewed_by": "ariel",
  "json_patch": [
    {
      "op": "add",
      "path": "/library/a-love-supreme-1965",
      "value": {
        "title": "A Love Supreme",
        "artist": "John Coltrane",
        "added_at": "2026-12-22T02:31:15.428454Z",
        "proposal_id": "HITL-AEBABB62"
      }
    }
  ],
  "detail": {}
}
```

- ✅ La cadena está completa: `INTENT_RECEIVED → SKILL_LOADED → HITL_PROPOSAL_CREATED → HITL_APPROVED → MCP_TOOL_COMMITTED`
- ✅ Toda la cadena es del mismo Oyente
- ✅ `INTENT_RECEIVED` trae los `selected_ids`
- ✅ `HITL_PROPOSAL_CREATED` trae los `selected_ids`
- ✅ `MCP_TOOL_COMMITTED` trae los `selected_ids`
- ✅ `SKILL_LOADED` dice qué versión de la skill se usó
- ✅ `HITL_PROPOSAL_CREATED` trae la misma `skill_version`
- ✅ `MCP_TOOL_COMMITTED` trae la misma `skill_version`
- ✅ `HITL_PROPOSAL_CREATED` trae el `proposal_id`
- ✅ `HITL_APPROVED` trae el `proposal_id`
- ✅ `MCP_TOOL_COMMITTED` trae el `proposal_id`
- ✅ La Propuesta la creó `propose_add_to_library`
- ✅ `HITL_APPROVED` dice qué MCP Tool la aplicó
- ✅ `HITL_APPROVED` dice quién la aprobó
- ✅ `MCP_TOOL_COMMITTED` dice qué MCP Tool la aplicó
- ✅ `MCP_TOOL_COMMITTED` dice quién la aprobó
- ✅ `HITL_PROPOSAL_CREATED` trae el JSON Patch de la Propuesta
- ✅ `MCP_TOOL_COMMITTED` trae el JSON Patch aplicado

## 5. No hay claves expuestas

- ✅ `.env` y `Credenciales/` no están versionados
- ✅ `.gitignore` excluye `.env`
- ✅ `.gitignore` excluye `Credenciales/`
- ✅ Ningún otro archivo de claves está versionado o sin ignorar
- ✅ `.env.example` no le da valor a ninguna credencial

Se buscaron tokens con forma de clave y el valor de las claves configuradas en esta computadora (1). Si aparece una, se informa el archivo y la línea, nunca la clave.

- ✅ La evidencia de `docs/pruebas/` no contiene claves
- ✅ Tampoco el resto de los archivos versionados o sin ignorar

## Veredicto: APROBADA

Se cumplieron las 44 verificaciones.

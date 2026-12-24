# Contratos — Errores y auditoría

> [← Índice de contratos](../contratos.md)

## 9. Errores

Todos los errores siguen la forma de `HTTPException` de FastAPI:

```json
{ "detail": { "reason": "mcp_disabled", "message": "El agente/MCP está desactivado. Zero Blind Buttons impide mutar datos.", "trace_id": "6f1c…" } }
```

| Código | `reason` | Cuándo |
|---|---|---|
| `400` | `unknown_listener` | Falta `X-Listener-Id` o el Oyente no existe. |
| `404` | `unknown_album` | `GET /api/albums/{album_id}` con un id que no está en el Catálogo semilla, o `POST /cowork/intent` con alguno así en `selected_ids`. En ese caso se responde antes del router. |
| `403` | `forbidden_listener` | `reviewed_by` no coincide con el header o con el dueño de la Propuesta. |
| `404` | `unknown_proposal` | `POST /cowork/approve` con un `proposal_id` que no existe. |
| `409` | `proposal_already_resolved` | La Propuesta ya no estaba pendiente. |
| `409` | `patch_conflict` | El patch no aplica sobre el estado actual, o toca álbumes fuera de `selected_ids`. También en `/cowork/intent`, si la Biblioteca personal cambió mientras el modelo contestaba y la Propuesta ya no se puede crear. |
| `422` | (de FastAPI) | El pedido no cumple el contrato. |
| `503` | `mcp_disabled` | `/health` del MCP no responde o el MCP está apagado. Se chequea antes del LLM y de la base. También si el MCP se cae, se cuelga (5 s por llamada) o se apaga en medio de la vuelta. En `/cowork/approve`, eso no asegura que no se haya aplicado ([§6](aprobacion-y-patch.md#6-post-coworkapprove)). |
| `503` | `llm_unavailable` | Se agotó la `FALLBACK_CHAIN`, o un proveedor rechazó el pedido por un error de configuración (abajo). |
| `503` | `time_limit` | La vuelta pasó los 60 s (`TURN_TIMEOUT_SECONDS`). |

`trace_id` puede ser `null` si el error ocurre antes de generarlo, por ejemplo en un `400`.

### Cuándo se rota de proveedor

El cliente LLM recorre la `FALLBACK_CHAIN` en orden, sin reintentar con el mismo proveedor. Cada llamada LLM de la vuelta (la inicial y la corrección) empieza por el primero.

| Qué pasó | `cause` | Qué hace |
|---|---|---|
| `429`, o `413` (Groq lo usa si un solo pedido pasa los tokens por minuto de la cuenta) | `rate_limit` | rota |
| Más de 20 s (`LLM_TIMEOUT_SECONDS`), o `408` | `timeout` | rota |
| No se pudo conectar | `connection` | rota |
| `5xx` | `server_error` | rota |
| `200` con un objeto `error` (arriba de todo o dentro de la opción, como puede hacer OpenRouter), sin opciones o que no es JSON | `error_in_body` | rota |
| `400`, `401`, `402` o cualquier otro `4xx` | `configuration` | **corta** |

- **Error de configuración** (clave inválida, sin saldo, modelo que no existe). No se rota: otro proveedor lo taparía y se repetiría en cada vuelta. El Oyente recibe el mismo `503 llm_unavailable` que con la cadena agotada, porque para él es lo mismo y no lo puede arreglar. La diferencia queda para quien opera: `LLM_UNAVAILABLE` con `reason: "configuration_error"` y una línea `ERROR` en el log del servidor con el proveedor y el status.
- **Proveedor sin clave.** No participa: se saltea sin llamarlo y no genera `LLM_FALLBACK`. Alcanza con configurar una clave, así que no es un error. Queda en `without_key` si la cadena se agota.
- **Nombre desconocido en `FALLBACK_CHAIN`, o un Hard Stop que no es un número positivo:** la API no arranca y dice cuál es.
- **Opciones por proveedor.** Todos reciben el mismo prompt, pero no aceptan lo mismo. `openrouter`, con su modelo `:free` por defecto, no garantiza un schema: se le pide `json_object` y la forma sale del ejemplo de la skill. Los demás reciben el JSON Schema estricto. `reasoning_effort` va en `low` para `groq` y `huggingface`, en `none` para `ollama`, y a `openrouter` no se le manda.

### Límite de tiempo de la vuelta

Los 60 s cuentan desde que el pedido es válido e incluyen todo: lecturas del MCP, las dos llamadas LLM y las rotaciones. Al vencerse se cancela lo que esté en curso, así que una respuesta tardía del modelo se descarta y no escribe nada. El límite deja de correr cuando la vuelta ya tiene su resultado y empieza a escribirlo: nunca se responde `time_limit` por un cambio que sí se guardó.

## 10. Auditoría: `log_event`, `audit_log` y `audit_trace.jsonl`

- **Fuente de verdad:** la tabla `audit_log`. FastAPI registra sus eventos con la Tool MCP `log_event` y además en el log del servidor, con `trace_id`.
- **Entrada de `log_event`:** `{trace_id, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail}`. `id` y `ts` los pone la base. Solo `trace_id` (UUID v4) y `stage` son obligatorios; `stage` es una de las etapas de abajo, salvo `MCP_DISABLED`, y no se aceptan otros campos.
- **Qué va en `detail`:** lo que no tiene columna propia, como `selected_ids`, `json_patch`, `skill_version`, `human_intent`, `cause`, `reason`, el proveedor LLM y el Hard Stop activado.
- **Exportación:** el script `export_audit_trace.py` vuelca `docs/pruebas/audit_trace.jsonl`, una línea por fila de la tabla entera, en orden cronológico, con los campos que no tienen dato en `null`. `skill_version`, `selected_ids` y `json_patch` salen de `detail`, que conserva el resto. `ts` va en UTC con microsegundos, para que se vea el orden de los eventos de una misma transacción. Corre solo, sin las pruebas, y pasa por el mismo `Output` que ellas:

```json
{"ts": "2026-12-21T15:02:11.482913Z", "trace_id": "6f1c…", "stage": "MCP_TOOL_COMMITTED", "listener_id": "ariel", "skill": "add_to_library", "skill_version": "1.0.0", "mcp_tool": "confirm_add_to_library", "proposal_id": "HITL-8F3A19C2", "selected_ids": ["a-love-supreme-1965"], "reviewed_by": "ariel", "json_patch": [{"op": "add", "path": "/library/a-love-supreme-1965", "value": {"…": "…"}}], "detail": {}}
```

### Etapas (`stage`)

| `stage` | Quién la registra | `detail` típico |
|---|---|---|
| `INTENT_RECEIVED` | FastAPI | `selected_ids`, `current_view`, `human_intent`, `constraints` |
| `ROUTER_NO_SKILL` | FastAPI | `cause`: `none` \| `ambiguous` |
| `SKILL_LOADED` | FastAPI | `skill_version` |
| `LLM_FALLBACK` | FastAPI | `failed_provider`, `next_provider`, `cause` y `status` (`null` si no hubo respuesta) |
| `LLM_UNAVAILABLE` | FastAPI | `reason`: `chain_exhausted` \| `configuration_error`; `attempts`: `provider`, `cause` y `status` de cada intento; `without_key`: los que no tenían clave |
| `VALIDATION_FAILED` | FastAPI | `attempt` (1 o 2), `error` |
| `HARD_STOP` | FastAPI | `limit`: `TURN_TIMEOUT_SECONDS`; `seconds` |
| `ABSTENTION` | FastAPI | `reason` |
| `RECOMMENDATIONS_DELIVERED` | FastAPI | `album_ids`: los recomendados |
| `HITL_PROPOSAL_CREATED` | MCP (`propose_add_to_library`, `propose_remove_from_library`) | `selected_ids`, `json_patch`, `skill_version` |
| `HITL_APPROVED` | MCP (`confirm_add_to_library`, `confirm_remove_from_library`) | — |
| `MCP_TOOL_COMMITTED` | MCP (`confirm_add_to_library`, `confirm_remove_from_library`) | `selected_ids`, `json_patch`, `skill_version` |
| `HITL_CANCELLED` | MCP (`cancel_proposal`) | — |
| `MCP_DISABLED` | solo el log del servidor | con el MCP apagado, `log_event` no está disponible |

La doble coincidencia del router (`ROUTER_NO_SKILL` con `cause: ambiguous`) va también a `audit_log`. Esto corrige lo que decía el [ADR 0003](../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md), que la mandaba solo al log del servidor.

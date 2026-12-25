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
| `400` con `code: json_validate_failed`: el modelo no logró generar el formato pedido | `generation_failed` | rota |
| `402` (sin saldo) | `no_credit` | rota, y deja una línea `ERROR` |
| Cualquier otro `400`, `401` o el resto de los `4xx` | `configuration` | **corta** |

- **Sin saldo.** Es una cuota agotada más, así que la vuelta sigue con el próximo proveedor. Como alguien tiene que cargar saldo, además queda una línea `ERROR` en el log del servidor con el proveedor y el status, también si era el último. Esto cambia lo decidido en [#41](https://github.com/Nicolas725/blue-journey-utn/issues/41), que cortaba la cadena.
- **Fallo de generación.** El pedido está bien y otro proveedor puede contestarlo. Groq lo informa como un `400`, igual que un pedido mal armado: solo el `code` los distingue.
- **Error de configuración** (clave inválida, modelo que no existe). No se rota: otro proveedor lo taparía y se repetiría en cada vuelta. El Oyente recibe el mismo `503 llm_unavailable` que con la cadena agotada, porque para él es lo mismo y no lo puede arreglar. La diferencia queda para quien opera: `LLM_UNAVAILABLE` con `reason: "configuration_error"` y una línea `ERROR` en el log del servidor con el proveedor y el status.
- **Proveedor sin clave.** No participa: se saltea sin llamarlo y no genera `LLM_FALLBACK`. Alcanza con configurar una clave, así que no es un error. Queda en `without_key` si la cadena se agota.
- **Nombre desconocido en `FALLBACK_CHAIN`, un Hard Stop que no es un número positivo, o un `NAME_CONTROL_ENABLED` que no es verdadero ni falso:** la API no arranca y dice cuál es.
- **Opciones por proveedor.** Todos reciben el mismo prompt y el mismo JSON Schema estricto. Cambian el nombre del límite de salida (`max_completion_tokens` en `groq`, `max_tokens` en los demás) y cómo se limita el razonamiento, que sale de ese mismo límite: `reasoning_effort` va en `low` para `groq` y `huggingface` y en `none` para `ollama`, y `openrouter` recibe `reasoning: {"enabled": false}`.
- **Modelo de `openrouter`:** `nvidia/nemotron-3.5-super-vl:free`, que declara `structured_outputs` y permite apagar el razonamiento. Un modelo que no lo declare puede no respetar el esquema. El 24/12/2026 respondió bien con las 3 skills y el servicio real.

### Límite de tiempo de la vuelta

Los 60 s cuentan desde que el pedido es válido e incluyen todo: lecturas del MCP, las dos llamadas LLM y las rotaciones. Al vencerse se cancela lo que esté en curso, así que una respuesta tardía del modelo se descarta y no escribe nada. El límite deja de correr cuando la vuelta ya tiene su resultado y empieza a escribirlo: nunca se responde `time_limit` por un cambio que sí se guardó.

## 10. Auditoría: `log_event`, `audit_log` y `audit_trace.jsonl`

- **Fuente de verdad:** la tabla `audit_log`. FastAPI registra sus eventos con la Tool MCP `log_event` y además en el log del servidor, con `trace_id`.
- **Entrada de `log_event`:** `{trace_id, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail}`. `id` y `ts` los pone la base. Solo `trace_id` (UUID v4) y `stage` son obligatorios; `stage` es una de las etapas de abajo, salvo `MCP_DISABLED`, y no se aceptan otros campos.
- **Qué va en `detail`:** lo que no tiene columna propia, como `selected_ids`, `json_patch`, `skill_version`, `human_intent`, `cause`, `reason`, el proveedor LLM con su modelo y sus tokens, los `diagnostics` de cada llamada, y el Hard Stop activado.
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
| `LLM_ANSWERED` | FastAPI | `provider`, `model` (el que se le pidió), `input_tokens` y `output_tokens` (`null` si el proveedor no los informa o no son un número), `diagnostics` |
| `LLM_FALLBACK` | FastAPI | `failed_provider`, `next_provider`, `cause`, `status` (`null` si no hubo respuesta) y `diagnostics` |
| `LLM_UNAVAILABLE` | FastAPI | `reason`: `chain_exhausted` \| `configuration_error`; `attempts`: `provider`, `cause`, `status` y `diagnostics` de cada intento; `without_key`: los que no tenían clave |
| `VALIDATION_FAILED` | FastAPI | `attempt` (1 o 2), `error` |
| `HARD_STOP` | FastAPI | `limit`: `TURN_TIMEOUT_SECONDS`; `seconds` |
| `ABSTENTION` | FastAPI | `reason` |
| `RECOMMENDATIONS_DELIVERED` | FastAPI | `album_ids`: los recomendados |
| `HITL_PROPOSAL_CREATED` | MCP (`propose_add_to_library`, `propose_remove_from_library`) | `selected_ids`, `json_patch`, `skill_version` |
| `HITL_APPROVED` | MCP (`confirm_add_to_library`, `confirm_remove_from_library`) | — |
| `MCP_TOOL_COMMITTED` | MCP (`confirm_add_to_library`, `confirm_remove_from_library`) | `selected_ids`, `json_patch`, `skill_version` |
| `HITL_CANCELLED` | MCP (`cancel_proposal`) | — |
| `MCP_DISABLED` | solo el log del servidor | con el MCP apagado, `log_event` no está disponible |

`LLM_ANSWERED` se registra una vez por cada respuesta que entrega un proveedor, con cualquier skill y también en la corrección, antes de validarla. Una vuelta con corrección tiene dos. Un proveedor que falla no genera `LLM_ANSWERED`, sino `LLM_FALLBACK` o `LLM_UNAVAILABLE`.

#### `diagnostics`: qué pasó en cada llamada a un proveedor

Va igual al log del servidor. Salvo `duration_ms`, un campo está solo si el proveedor informó el dato.

| Campo | Qué es |
|---|---|
| `duration_ms` | cuánto tardó la llamada |
| `finish_reason` | cómo terminó la respuesta: `stop`, `length` (llegó al máximo de tokens), `content_filter`, `tool_calls`, `function_call` o `error` |
| `reasoning_tokens` | los de razonamiento, ya contados en `output_tokens` |
| `requests_per_day_limit`, `requests_per_day_remaining`, `requests_per_day_reset_seconds` | de los headers `x-ratelimit-*-requests` de Groq, que son **por día** |
| `tokens_per_minute_limit`, `tokens_per_minute_remaining`, `tokens_per_minute_reset_seconds` | de los headers `x-ratelimit-*-tokens` de Groq, que son **por minuto** |
| `retry_after_seconds` | del header `retry-after`, si viene en segundos |
| `error_code`, `error_type` | el `code` y el `type` del error, copiados tal cual si tienen forma de identificador: hasta 5 palabras de 2 a 20 letras minúsculas unidas con `_`, sin números ni un prefijo de cuenta o de clave (`org_`, `user_`, `project_`, `key_`, `gsk_`, `sk_`, `hf_`) |
| `output_limit_reached` | en `generation_failed`: si el mensaje dice que se cortó por llegar al máximo de tokens de salida |
| `exceeded_limit` | en un `429` o un `413`: `requests_per_minute`, `requests_per_day`, `tokens_per_minute` o `tokens_per_day` |
| `exceeded_limit_value`, `exceeded_limit_used`, `exceeded_limit_requested` | los números de ese límite, si el mensaje los trae |

- **Qué no se guarda nunca:** el mensaje del proveedor, `failed_generation`, el id de la organización ni una clave. El código busca en ellos los valores de esta tabla y descarta el resto.
- **Los únicos textos que elige el proveedor** son `error_code` y `error_type`. Uno desconocido también se guarda, porque hace falta para diagnosticar un `400`. El control mira la forma, no el significado. Los demás textos de la tabla salen de una lista cerrada.
- **Los headers de otros proveedores** no se registran, salvo `retry-after`: con los mismos nombres pueden medir otro período.
- **Un dato ausente o con otra forma** se omite y no afecta la vuelta.
- **Groq no informa los tokens que quedan por día.** Qué se puede saber y cómo está en las [notas de desarrollo](../agents/dev-notes.md#llm-real-y-pruebas).

La doble coincidencia del router (`ROUTER_NO_SKILL` con `cause: ambiguous`) va también a `audit_log`. Esto corrige lo que decía el [ADR 0003](../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md), que la mandaba solo al log del servidor.

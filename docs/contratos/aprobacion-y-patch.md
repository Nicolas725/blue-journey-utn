# Contratos — `POST /cowork/approve` y JSON Patch

> [← Índice de contratos](../contratos.md)

## 6. `POST /cowork/approve`

### Pedido: `ApprovalRequest`

```json
{ "proposal_id": "HITL-8F3A19C2", "approved": true, "reviewed_by": "ariel" }
```

`reviewed_by` tiene que coincidir con el header `X-Listener-Id` y con el `listener_id` de la Propuesta. Si no coincide: `403 forbidden_listener`. `approved` tiene que ser un booleano: un texto como `"true"` responde `422`.

**Orden de los chequeos.** MCP encendido (`503 mcp_disabled`), Oyente (`400 unknown_listener`), forma del pedido (`422`), Propuesta (`404 unknown_proposal`), dueño (`403 forbidden_listener`) y estado (`409 proposal_already_resolved`). La Tool vuelve a controlar los tres últimos con la fila bloqueada, así que de dos decisiones simultáneas gana una sola. Los errores posteriores al `404` llevan el `trace_id` de la Propuesta.

### Respuesta: `ApprovalResponse`

```json
{ "status": "COMMITTED", "proposal_id": "HITL-8F3A19C2", "trace_id": "6f1c…",
  "json_patch": [ { "op": "add", "path": "/library/a-love-supreme-1965", "value": { "title": "A Love Supreme", "artist": "John Coltrane", "added_at": "2026-12-21T15:02:11Z", "proposal_id": "HITL-8F3A19C2" } } ] }
```

```json
{ "status": "CANCELLED_BY_HUMAN", "proposal_id": "HITL-8F3A19C2", "trace_id": "6f1c…" }
```

El `trace_id` es el de la Propuesta, así que las dos vueltas quedan unidas en una sola traza.

### Transiciones

Todas las hace el MCP, que es el único escritor ([ADR 0002](../adr/0002-mcp-proceso-aparte-unico-escritor.md)).

- **Aprobar.** `confirm_add_to_library` hace, en **una sola transacción**: `AWAITING_HUMAN_APPROVAL → APPROVED`, el `INSERT` en `personal_library` y `→ COMMITTED`. `APPROVED` queda como evento de auditoría (`HITL_APPROVED`), nunca como estado final.
  - Antes de escribir, verifica que el patch solo traiga operaciones `add` sobre álbumes de `proposals.selected_ids`. Si no, rollback y `409 patch_conflict`.
  - Si el patch choca con el estado actual porque alguno de los álbumes ya está, hace rollback, la Propuesta sigue en `AWAITING_HUMAN_APPROVAL` y responde `409 patch_conflict`. Lo decide la escritura misma, por la cantidad de filas que cambió: en RFC 6902, un `add` sobre una clave que ya existe la reemplaza, no falla. Así, de dos Propuestas distintas con el mismo álbum aprobadas a la vez también entra una sola.
  - Si la Propuesta ya no estaba en `AWAITING_HUMAN_APPROVAL` (la Tool lo lee con la fila bloqueada, `SELECT … FOR UPDATE`): `409 proposal_already_resolved`.
- **Quitar.** `confirm_remove_from_library` sigue los mismos pasos, con un `DELETE` en `personal_library` en lugar del `INSERT`. El patch solo puede traer operaciones `remove`. Si alguno de los álbumes ya no está en la Biblioteca, el `DELETE` borra menos filas que las del patch y responde `409 patch_conflict`.
- **Qué Tool se llama.** `/cowork/approve` elige la Tool de confirmación según `proposals.operation_type`: `confirm_add_to_library` o `confirm_remove_from_library`.
- **Cancelar.** `cancel_proposal` pasa la Propuesta a `CANCELLED_BY_HUMAN` sin tocar la Biblioteca personal. Sirve para los dos tipos de Propuesta.

### Cuando no se sabe si la decisión se aplicó

Si el MCP se cae o pasa los 5 s después de recibir la Tool, pudo haber guardado el cambio sin que la API se entere.

- **Qué recibe el Oyente.** `503 mcp_disabled`, con un `message` que no afirma ninguna de las dos cosas: «El agente dejó de contestar y no sabemos si tu decisión llegó a aplicarse…». Si el MCP ya estaba apagado, o rechazó la Tool por estarlo, no se guardó nada y el `message` es el de siempre.
- **Cómo se sale.** Volviendo a decidir, con la misma respuesta o con la otra. Si la primera se había guardado, la Tool contesta `409 proposal_already_resolved`: no se aplica dos veces, y la webapp vuelve a leer la Biblioteca personal. Si no, vale la decisión nueva. Si la primera sigue en curso, la segunda espera a que suelte la fila.
- **Por qué no se contesta `COMMITTED` al reintentar.** Una segunda aprobación recibe siempre `409`: así, «dos aprobaciones, un solo cambio» vale también para los reintentos. La API tampoco lee el estado de la Propuesta por su cuenta, porque una Tool demorada puede guardar justo después.

**Cómo se interpreta la historia 29.** La [spec del prototipo](https://github.com/Nicolas725/blue-journey-utn/issues/32) pide que, si la aprobación falla, el error se vea dentro del modal y la Propuesta siga pendiente. El equipo aceptó este comportamiento como su interpretación ([decisión](https://github.com/Nicolas725/blue-journey-utn/issues/52)):

- El error aparece dentro del modal, sin cerrarlo, y el Oyente puede volver a decidir. La Propuesta sigue pendiente, salvo que el MCP haya guardado la decisión sin llegar a contestar: por eso el mensaje no afirma ninguna de las dos cosas.
- Dos errores sí cierran el modal, porque ya no hay nada que decidir: `proposal_already_resolved` y `unknown_proposal` ([§12](webapp-y-pruebas.md#12-webapp-qué-pedido-emite-cada-control)).

### El freno en el grafo

- **Pausa.** `propose_change` guarda la Propuesta y el nodo siguiente, `human_gate`, solo llama a `interrupt()` con la tarjeta `HITL_DIFF_CARD`. LangGraph vuelve a ejecutar entero el nodo que se pausó, así que ahí no puede haber nada más.
- **Reanudación.** `/cowork/approve` reanuda el hilo `proposal_id` con `Command(resume=…)`, y `resolve_proposal` llama a la Tool. La decisión que se aplica es siempre la del pedido actual: si un intento anterior falló después del freno, el Oyente puede volver con otra.
- **La fuente de verdad es `proposals`, no el checkpoint.** Si el checkpoint falta o quedó en otro punto, la decisión se aplica igual, con la misma Tool y los mismos controles. La respuesta es siempre la de la Tool a ese pedido, nunca el resultado que haya dejado en el grafo otra decisión simultánea.
- **Qué Tool puede llamar.** El código controla que esté en `allowed_mcp_tools` de la skill que creó la Propuesta, también si después se la deshabilitó. Si no está, es un error de la `SKILL.md`: `500`, sin llamar a la Tool.
- **Una Propuesta que el Oyente no llegó a ver.** Si el MCP la guarda pero se cae antes de contestar, la respuesta es `503 mcp_disabled`. La fila queda en `AWAITING_HUMAN_APPROVAL`: nadie recibió su `proposal_id` y la Biblioteca personal no cambió.

### Hasta dónde llega el freno

El freno HITL vale para el agente y la webapp: por ahí, la Biblioteca personal solo cambia con una Propuesta que el Oyente aprobó. El prototipo es local y no autentica, así que la API y el MCP confían en quien los llama. Un programa de la misma máquina que llame directo al MCP puede proponer y confirmar en nombre de un Oyente, y `confirm_*` no recibe ninguna prueba de que haya aprobado. El login queda como línea futura.

## 7. JSON Patch

JSON Patch es el estándar [RFC 6902](https://datatracker.ietf.org/doc/html/rfc6902): describe un cambio sobre un documento JSON como una lista de operaciones (`add`, `remove`, `replace`, `move`, `copy`, `test`) con un `path` dentro del documento.

En Blue Journey se usa así:

1. **Lo exige la consigna**: la UI recibe deltas (JSON Patch) y la respuesta `COMMITTED` trae `json_patch`.
2. **Se calcula una sola vez**, en la fase 1, con `jsonpatch.make_patch` sobre el documento `{"library": …}` de `GET /api/library`, y se guarda en `proposals.json_patch`. Es el mismo patch que se muestra en la tarjeta, el que se aplica en `confirm` y el que vuelve en `COMMITTED`. La única diferencia es `added_at`, que pasa de `null` al momento real de la escritura. La fila de `proposals` conserva el patch como lo vio el Oyente; el que lleva la fecha es el de `COMMITTED` y el de la auditoría.
3. **React lo aplica** sobre la Biblioteca personal que tiene en memoria, con `fast-json-patch` o similar, sin recargar.
4. **Queda en la auditoría**, en `detail.json_patch` de la línea `MCP_TOOL_COMMITTED`.

En los `path`, los slugs con `~` o `/` se escapan como `~0` y `~1`. Los slugs actuales no los usan.

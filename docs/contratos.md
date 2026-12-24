# Contratos de Blue Journey (Entrega 2)

Índice de los contratos Pydantic, endpoints HTTP, JSON Patch, auditoría, skills, webapp y escenarios de prueba de Blue Journey.

Las reglas generales (idioma, ubicación en `app/contracts/` y validación `extra="forbid"`) están al inicio de [modelo-y-oyentes.md](contratos/modelo-y-oyentes.md).

## Cuándo leer cada documento

| Documento | Secciones | Cuándo leerlo |
|---|---|---|
| [`contratos/modelo-y-oyentes.md`](contratos/modelo-y-oyentes.md) | Reglas generales, §1 Mapeo dominio → código, §2 Oyentes y Selector de Oyente, §8 Ids y propagación | Al tocar esquema SQL, nombres de dominio/código, header `X-Listener-Id`, `trace_id` o `proposal_id`. |
| [`contratos/api-lectura.md`](contratos/api-lectura.md) | §3 Endpoints | Al trabajar con `GET /api/*`, `GET /health` o el mapa de rutas/headers con el MCP apagado. |
| [`contratos/cowork-y-llm.md`](contratos/cowork-y-llm.md) | §4 `POST /cowork/intent`, §5 Salida estructurada del LLM | Al cambiar pedidos/respuestas de intención, `IntentResponse`, modelos de salida Pydantic o el validador determinístico. |
| [`contratos/aprobacion-y-patch.md`](contratos/aprobacion-y-patch.md) | §6 `POST /cowork/approve`, §7 JSON Patch | Al tocar aprobación/cancelación HITL, transiciones en el MCP, pausa en LangGraph (`human_gate`) o RFC 6902. |
| [`contratos/errores-y-auditoria.md`](contratos/errores-y-auditoria.md) | §9 Errores, §10 Auditoría (`log_event`, `audit_log` y `audit_trace.jsonl`) | Al manejar códigos HTTP/razones de error, rotación de `FALLBACK_CHAIN`, Hard Stops o etapas de auditoría. |
| [`contratos/skills-y-mcp.md`](contratos/skills-y-mcp.md) | §11 Skills, router y MCP Resources | Al editar `SKILL.md`, el router por reglas, el Resource `candidates` o el armado/recorte de candidatos para el LLM. |
| [`contratos/webapp-y-pruebas.md`](contratos/webapp-y-pruebas.md) | §12 Webapp: qué pedido emite cada control, §13 Escenarios de prueba y evidencia | Al trabajar en la UI (`frontend/`), los scripts `proof_*.py`, `export_audit_trace.py` o la evidencia en `docs/pruebas/`. |

> Nota histórica: [`docs/entregas/entrega_2/DISCREPANCIAS.md`](entregas/entrega_2/DISCREPANCIAS.md) cita números de línea del archivo monolítico original en el commit `bfad01b` (`git show bfad01b:docs/contratos.md`).

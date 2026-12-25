# Agente con una llamada LLM estructurada por vuelta, router por reglas y validador en código

> La decisión sigue vigente. El 24/12/2026 se corrigieron algunas frases y se sumaron notas, y el 25/12/2026 se agregó una más: la [actualización](#actualización-24122026) dice cuáles eran y qué cambió.

La Entrega 1 diseñó un Router SLM local, un Coordinador en bucle ReAct de hasta 4 pasos y un Critic LLM con T=0. El prototipo de la Entrega 2 **no construye ninguno de los tres**:

- **Router:** la skill se elige con **reglas deterministas**: primero `current_view`, después palabras clave de `human_intent`. Si no coincide ninguna regla, o coinciden dos o más, no se carga ninguna skill ni se llama al LLM, y la respuesta es `no_skill`. El caso de varias coincidencias se registra además en el log del servidor. Los [contratos (§10)](../contratos/errores-y-auditoria.md#10-auditoría-log_event-audit_log-y-audit_tracejsonl) cambiaron esto: también va a `audit_log` como `ROUTER_NO_SKILL` con `cause: ambiguous`.
- **Agente:** **un grafo fijo por skill** en el que el código lee los MCP Resources de los `selected_ids` y hace **una sola llamada al LLM con salida Pydantic**. El código valida que la Tool elegida ([la deriva el código](#actualización-24122026)) esté en `allowed_mcp_tools` de la skill y que los ids estén dentro de los `selected_ids`, y recién ahí la ejecuta. (Al construirlo quedó **un solo grafo** con una rama por tipo de skill: comparten la llamada al LLM y el validador.)
- **Critic:** se reemplaza por un **validador determinístico**. Admite una sola corrección; si falla de nuevo, el sistema se abstiene.

El motivo principal es la `FALLBACK_CHAIN` (`groq,openrouter,huggingface,ollama`). Ollama no soporta `tool_choice`, y el tool calling de los modelos `:free` no es confiable. Con salida estructurada, todos los proveedores reciben el mismo formato pedido y pasan por el mismo validador. Que el modelo respete ese formato depende de cada uno: si no lo respeta, actúa el validador, con una corrección o una **Abstención** ([salvo que el proveedor lo informe como un error](#actualización-24122026)). El LLM sigue decidiendo lo de fondo: qué recomendar, cómo explicarlo y qué Propuesta armar. El código solo decide lo que no debe quedar librado al modelo.

## Considered Options

- **ReAct con tool calling nativo** (el LLM elige Tools en hasta N pasos): es el patrón de la Entrega 1 y muestra más autonomía. Lo descartamos porque depende del proveedor, puede repetir llamadas o no terminar, y gasta de 3 a 5 llamadas por vuelta (OpenRouter da 50 pedidos por día).
- **Router SLM** (`qwen3:4b` en Ollama sobre CPU, o un modelo chico en la nube): es lento en nuestras CPU, y Groq ya no ofrece gratis un modelo chico. Con dos skills ([hoy tres](#actualización-24122026)), las reglas alcanzan, cuestan $0, suman 0 s de latencia y hacen que la Prueba 2 sea reproducible. La [guía del Filtro Gandalf](../consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md) acepta las dos variantes; la [consigna](../consignas_y_referencias/Entrega_final_SCEU.md) nombra un SLM rápido.
- **Critic LLM con T=0:** duplica las llamadas, y su veredicto puede cambiar según el proveedor. Como la evidencia ya viene acotada por el KAG (hasta 8 candidatos de `album_relations`, [entre otras conexiones](#actualización-24122026)), el código puede garantizar los discos, la evidencia y los enlaces. El texto de `explanation` lo redacta el modelo y no está garantizado.

## Consequences

- **Hard Stops** (en el código y configurables por `.env`; [no todos dejan registro en la auditoría](#actualización-24122026)): 2 llamadas LLM por vuelta (1 + 1 corrección), 20 s por proveedor (se rota al siguiente), 60 s por vuelta (`503` con motivo `time_limit`), 1.500 tokens de salida y 8 candidatos. `max_coordinator_steps` y el cap de 30.000 tokens de la Entrega 1 ya no aplican.
- **Abstención** (`200`, `response_type: "abstention"`, nunca crea una Propuesta) en tres casos ([hoy son cinco motivos](#actualización-24122026)): el álbum no tiene candidatos (compuerta antes del LLM), el LLM declara que la evidencia no le alcanza, o el validador falla dos veces.
- Si se agota la `FALLBACK_CHAIN`, la respuesta es `503` con motivo `llm_unavailable`.
- **Temperatura por skill**, declarada en el frontmatter de cada `SKILL.md`: 0.3 en `recommend_albums` y 0 en `add_to_library` y `remove_from_library`.
- FastAPI no puede escribir en `audit_log` ([ADR 0002](0002-mcp-proceso-aparte-unico-escritor.md)), así que registra sus eventos (router, LLM, validación, Hard Stops) con una Tool MCP `log_event`, y además en el log del servidor con `trace_id`.
- **El informe debe incluir:** la comparación entre ReAct con tool calling y una llamada estructurada, con la justificación de la elección; el recorte del Router SLM local, con el SLM y LoRA como líneas futuras; el reemplazo del Critic LLM por el validador; y el Worst-Case Tokens recalculado para el prototipo, [con la corrección incluida](#actualización-24122026). El ReAct de 4 pasos y el Critic eran el diseño de la Entrega 1: el prototipo no los construye y no quedan como trabajo pendiente.

## Actualización (24/12/2026)

La decisión no cambia: una llamada estructurada por vuelta, router por reglas y validador en código. El equipo pidió estos ajustes en el [registro de discrepancias](../entregas/entrega_2/DISCREPANCIAS.md).

### Frases corregidas

| Decía | Por qué se corrigió | Registro |
|---|---|---|
| «Con salida estructurada, la vuelta se comporta igual con cualquier proveedor que la atienda, así que la rotación de la Prueba 4 no pone en riesgo la demo.» | Lo igual con todos es el formato pedido y el validador. Que el modelo lo respete depende de cada uno (abajo). | D-14 |
| «Como la evidencia ya viene acotada por el KAG […], validarla en código alcanza.» | El código garantiza los discos, la evidencia y los enlaces, no lo que afirma el texto de la explicación. | D-08 |
| «La consigna acepta las dos variantes.» | Quien acepta reglas o un SLM es la guía. La consigna nombra un SLM. | D-24 |
| Los Hard Stops quedan «registrados en la auditoría cuando se activan». | No todos dejan un evento (abajo). | D-26 |
| Worst-Case Tokens: «2 llamadas × (prompt + 1.500 de salida)». | La corrección manda un pedido más largo (abajo). | D-27 |
| «El ReAct de 4 pasos y el Critic se mantienen como diseño del sistema completo.» | Eran el diseño de la Entrega 1. Los reemplazan la llamada única y el validador, y no son trabajo pendiente. | D-30 |
| «o coinciden dos» | Pueden coincidir las tres skills: es «dos o más». | D-51 |

### Notas

- **Skills (D-25).** Hoy son tres: se sumó `remove_from_library`, con temperatura 0. El argumento a favor de las reglas se sostiene igual con tres.
- **Quién elige la Tool (D-25).** El modelo elige álbumes y redacta. El código decide la Tool a partir de la skill o de la operación de la **Propuesta**.
- **Motivos de Abstención (D-25).** Son cinco: `no_candidates`, `already_in_library`, `not_in_library`, `llm_abstained` y `validation_failed` ([contratos §4](../contratos/cowork-y-llm.md#4-post-coworkintent)).
- **De dónde salen los candidatos (D-25).** De cinco tipos de conexión, no solo de `album_relations`: `documentary_relation`, `shared_musician`, `same_style`, `same_label` y `bridge_musician` ([contratos §11](../contratos/skills-y-mcp.md#11-skills-router-y-mcp-resources)).
- **Por qué ReAct no hizo falta (D-30).** El recorrido de cada skill es fijo y conocido, así que alcanza con una llamada.
- **Orden de la `FALLBACK_CHAIN` (D-13).** Se mantiene. Groq va primero porque es gratuito, respeta el formato pedido y está probado con el servicio real. Ollama va último y no se probó: sin GPU puede no llegar a contestar en 20 s.
- **Por qué 20 s por proveedor y 60 s por vuelta (D-29).** Para dejar tiempo de pasar a otro proveedor si el primero no contesta. Reemplazan a los 25 s de la Entrega 1.
- **Qué registro deja cada Hard Stop (D-26):**

  | Límite | Qué queda en `audit_log` |
  |---|---|
  | 60 s por vuelta | `HARD_STOP` |
  | 20 s por proveedor | `LLM_FALLBACK` con `cause: timeout`; si era el último de la cadena, `LLM_UNAVAILABLE` |
  | 2 llamadas por vuelta | `VALIDATION_FAILED` con `attempt: 2` |
  | 1.500 tokens de salida | ningún evento propio. Se ve en los `diagnostics` de la llamada: `finish_reason: length` si el proveedor entregó la respuesta cortada, u `output_limit_reached: true` si contestó con un error ([contratos §10](../contratos/errores-y-auditoria.md#diagnostics-qué-pasó-en-cada-llamada-a-un-proveedor)) |
  | 8 candidatos | ningún evento propio |

- **Cuando el proveedor informa que el modelo no respetó el formato (25/12/2026, [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50)).** Groq revisa el formato antes de entregar la respuesta. Si no se cumple, contesta un `400` con `code: json_validate_failed` y no hay una salida que validar. En ese caso no actúa el validador ni se gasta la corrección: la llamada pasa al siguiente proveedor, con `cause: generation_failed` ([contratos §9](../contratos/errores-y-auditoria.md#cuándo-se-rota-de-proveedor)). Si era el último, la respuesta es `503 llm_unavailable`. Toda salida que un proveedor sí entrega pasa por el validador, como antes.
- **Worst-Case Tokens (D-27).** Con la corrección incluida es `(P + S) + (P + R + E + S)`: P es el pedido, S la respuesta (hasta 1.500), R la respuesta rechazada y E el texto del error. Es una estimación. P se acota con un test que limita el pedido más largo a 6.500 × 3 caracteres (`tests/test_recommend_albums.py`), a unos 3 caracteres por token. Cada cambio de proveedor puede reenviar el pedido.
- **Qué mostró el OpenRouter real (D-14 y D-27, [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57)).** El 24/12/2026, `nvidia/nemotron-3.5-super-vl:free` respetó el esquema a la primera en los pedidos de las tres skills. Son pocas respuestas: no demuestra que lo haga siempre. El modelo anterior, `google/gemma-4-31b-it:free`, no llegó a probarse: contestó `429` por saturación de su proveedor. Tokens medidos, con un álbum seleccionado:

  | Skill | Entrada | Salida | Caracteres del pedido por token |
  |---|---|---|---|
  | `recommend_albums` | 3.114 | 220 | 3,3 |
  | `add_to_library` | 1.109 | 42 | 3,4 |
  | `remove_from_library` | 1.088 | 37 | 3,5 |

  Estimar P con 3 caracteres por token da un número algo mayor que el real. Desde [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57), los tokens de cada respuesta quedan en `audit_log` (`LLM_ANSWERED`).

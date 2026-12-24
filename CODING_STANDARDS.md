# Estándares de revisión de código

Criterio humano para revisar cambios en Blue Journey. Este documento se carga automáticamente en el flujo de `code-review` y recoge reglas para defectos que ningún linter ni formateador detecta: tests cuyo nombre promete más de lo que verifican, controles de seguridad incapaces de fallar y documentación técnica que queda atrás del código.

No duplica reglas de estilo, tipado ni formato ya verificadas por herramientas.

## Vocabulario obligatorio

Todo código, test, contrato, ADR y comentario de revisión respeta estrictamente el vocabulario de [`GLOSSARY.md`](GLOSSARY.md) (**Oyente**, **Selector de Oyente**, **Biblioteca personal**, **Catálogo semilla**, **Recomendación**, **Abstención**, **Propuesta**, **Botón ciego**). Si un diff introduce alguno de los términos marcados en `_Avoid_` en ese glosario, se señala en la revisión.

---

## Regla 1 — Todo test cuyo nombre afirma «nunca» o «siempre» cubre todas las operaciones aplicables

Si el nombre de un test afirma un invariante absoluto (`nunca`, `siempre`, `never`, `always`, `every`), la revisión debe comprobar que el test ejercita **todas** las operaciones que pueden violar ese invariante (altas, bajas, modificaciones, repeticiones), no solo el caso más cómodo.

**Qué verificar en el diff:**

- Enumerar qué operaciones reales existen sobre el dato o la regla que el nombre protege.
- Confirmar que cada operación aplicable tiene cobertura explícita.
- Señalar como defecto cualquier aserción que recorte columnas, ignore diferencias o recree datos para hacer pasar el test en lugar de respetar el invariante.

**Ejemplo real en este repositorio (`9c3f0fe`, integrado en `bfad01b`):**

- **Defecto original:** al re-ejecutarse, `app/seed.py` corría `INSERT INTO personal_library (listener_id, album_id) VALUES (%s, %s) ON CONFLICT DO NOTHING` para cada **Oyente** y cada álbum inicial, de modo que volvía a insertar discos del **Catálogo semilla** que un **Oyente** había quitado mediante una **Propuesta** aprobada.
- **Por qué pasó inadvertido:** en `tests/test_seed_catalog.py`, `test_the_seed_never_undoes_what_a_listener_approved` solo insertaba un alta (`giant-steps-1960` con `proposal_id='HITL-8F3A19C2'`) y nunca probaba una baja. Además, `test_running_the_seed_again_restores_the_same_catalog` esperaba que el seed restaurara una fila borrada (`folk-singer-1964`) y recortaba `added_at` (`row[:added_at]`) para que la comparación diera igual.
- **Corrección:** `load_listeners()` (`app/seed.py:95-118`) ahora carga `INITIAL_LIBRARY` únicamente para los **Oyentes** creados en esa corrida (`listener.id not in existing`). En los tests se quitó la expectativa de restauración de `personal_library` (`tests/test_seed_catalog.py:47-61`), se agregó `test_running_the_seed_again_only_gives_the_initial_library_to_a_new_listener` (`tests/test_seed_catalog.py:64-72`) y se agregó `test_running_the_seed_again_does_not_bring_back_a_removed_album` (`tests/test_remove_from_library.py:220-229`) para cubrir la baja aprobada por una **Propuesta**.

---

## Regla 2 — Todo control de seguridad tiene un test que planta la falla y lo ve ponerse en rojo

Un control de seguridad (detección de claves expuestas, separación de permisos entre roles, validación de alcance de una Tool MCP, freno humano HITL) no se da por válido solo porque pase en el camino feliz. Debe existir un test automatizado que plante deliberadamente la violación real sobre la entrada que recibe el control y verifique que el control la detecta y falla.

**Qué verificar en el diff:**

- Confirmar que el control inspecciona los datos **antes** de que se oculten, saneen, trunquen o descarten.
- Verificar que hay al menos un test negativo que planta una falla concreta y comprueba el rechazo explícito (estado, excepción o código de salida).
- Comprobar que el chequeo también corre aunque un paso anterior de la prueba o del flujo haya fallado.

**Ejemplo real en este repositorio (`3728583`, integrado en `bfad01b`):**

- **Defecto original:** en `scripts/proof_4_traceability_fallback.py`, `exported_audit_log()` invocaba `export_audit_trace()` y escribía `docs/pruebas/audit_trace.jsonl` con las claves ya reemplazadas por `[OCULTO]` mediante `Output.redact()`. Luego `check_no_exposed_keys()` buscaba claves únicamente en esos archivos ya ocultos en disco, por lo que una clave real devuelta por un servicio o presente en `audit_log` nunca podía poner la Prueba 4 en `FALLIDA`.
- **Corrección:** `export_audit_trace()` (`scripts/export_audit_trace.py:25-30`) guarda el archivo oculto pero devuelve el texto crudo de `audit_log`; `exported_audit_log()` (`scripts/proof_4_traceability_fallback.py:153-163`) pasa ese texto sin ocultar a `proof.look_for_keys(AUDIT_TRACE.name, ...)` (línea 156). `scripts/proof_kit/anti_leak.py` agrega `exposed_keys_in()`, `configured_keys()`, `secret_values()` y `own_env()`; `scripts/proof_kit/proof.py:118-129` centraliza `look_for_keys()` y `check_no_exposed_answers()` para revisar respuestas HTTP, MCP Resources y el reporte sin ocultar, incluso si un chequeo previo falló.
- **Test que planta la falla:** `tests/test_proof_leaks.py` levanta un `StackStandIn` y un servidor HTTP local `Api`, inyecta claves (Groq, OpenRouter, HF, Bearer, variables configuradas y `.env`) en respuestas —incluso truncadas del reporte con `max_lines=1`— y en filas de la base, y verifica que la prueba termine `FALLIDA` con código de salida `1`.

---

## Regla 3 — Todo diff que cambia un comportamiento o un permiso actualiza en el mismo cambio el contrato o el ADR que lo describe

Cuando un diff cambia permisos SQL, reglas de negocio, cantidades, motivos de **Abstención**, skills, temperaturas, fuentes de candidatos o el reparto de decisiones entre el código y el LLM, el mismo cambio debe actualizar el documento temático correspondiente en [`docs/contratos/`](docs/contratos.md) (por ejemplo, [`modelo-y-oyentes.md`](docs/contratos/modelo-y-oyentes.md) para permisos y esquema, [`cowork-y-llm.md`](docs/contratos/cowork-y-llm.md) para motivos de **Abstención** y contratos del LLM, o [`skills-y-mcp.md`](docs/contratos/skills-y-mcp.md) para skills, temperaturas y candidatos; índice completo en [`docs/contratos.md`](docs/contratos.md)) y/o el ADR vigente en [`docs/adr/`](docs/adr/) (en un ADR, agregando una nota de actualización sin borrar la decisión original).

**Qué verificar en el diff:**

- Identificar si el código, el SQL o los tests cambian un comportamiento observable, un contrato de API/MCP o un permiso de base de datos.
- Exigir la actualización documental en el mismo commit o PR; no aceptar «se actualiza después».
- Revisar que el contrato y los ADR citados sigan coincidiendo con el código en nombres, cantidades y responsabilidades.

**Ejemplos reales en este repositorio** (registrados en [`docs/entregas/entrega_2/DISCREPANCIAS.md`](docs/entregas/entrega_2/DISCREPANCIAS.md), auditoría histórica en `bfad01b`):

- **D-23 — Permiso `DELETE` sobre `personal_library` para `bj_mcp`:** `db/init/30-grants.sql` otorga `GRANT DELETE ON personal_library TO bj_mcp;` y `tests/test_database_roles.py` lo verifica. Los contratos (§1) siguieron diciendo que los permisos quedaban igual que en [#7](https://github.com/Nicolas725/blue-journey-utn/issues/7), que solo listaba `SELECT, INSERT, UPDATE`, hasta que [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61) puso ahí la [tabla de permisos vigente](docs/contratos/modelo-y-oyentes.md#permisos-por-rol).
- **D-25 — Cuatro detalles que quedaron atrás en [`docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md`](docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md)**, corregidos con una [nota de actualización](docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026) en [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61):
  1. *Cantidad de skills y temperaturas:* el ADR hablaba de dos skills, cuando los contratos (§11) ya definían una tercera, `remove_from_library`, también con temperatura `0`.
  2. *Motivos de **Abstención**:* el ADR hablaba de «tres casos», cuando los contratos (§4) y `app/contracts/cowork.py` definían cinco (`no_candidates`, `already_in_library`, `not_in_library`, `llm_abstained`, `validation_failed`).
  3. *Origen de candidatos:* el ADR mencionaba «hasta 8 candidatos de `album_relations`», cuando los contratos (§11) definían cinco tipos de conexión (`documentary_relation`, `shared_musician`, `same_style`, `same_label`, `bridge_musician`).
  4. *Quién elige la Tool:* el ADR decía «la Tool elegida» de forma ambigua. En `app/agent/library_change.py`, el código deriva el nombre de la Tool a partir de la skill (`propose_*`) o de la operación (`confirm_*`), mientras el modelo elige álbumes y redacta.

---

## Checklist rápido de revisión

- [ ] Si un test promete «nunca» o «siempre», ¿ejercita todas las operaciones aplicables (alta, baja, modificación, repetición) sin recortar datos para pasar?
- [ ] Si el diff agrega o toca un control de seguridad, ¿corre sobre datos sin ocultar/truncar y tiene un test que planta la falla y lo ve ponerse en rojo?
- [ ] Si el diff cambia un comportamiento o un permiso, ¿actualiza el documento correspondiente en `docs/contratos/` (indexado desde `docs/contratos.md`) o el ADR vigente en el mismo cambio y respeta `GLOSSARY.md`?

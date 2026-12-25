# Registro de discrepancias de la Entrega 2

- **Commit auditado:** `bfad01bce63cc4cd3aeb942c1f5829c2c1e80205` (rama `dev`)
- **Fecha:** 22/12/2026
- **Spec:** [Auditoría de discrepancias e informe técnico](https://github.com/Nicolas725/blue-journey-utn/issues/58). La decisión se toma en [#60](https://github.com/Nicolas725/blue-journey-utn/issues/60).

Reúne los lugares donde la consigna, las decisiones, los documentos, el código y la evidencia no dicen lo mismo. **No resuelve nada:** cada entrada recomienda y el equipo decide.

## Resumen

| Impacto | Qué significa | Entradas | Cantidad |
|---|---|---|:-:|
| **Bloquea** | Pone en riesgo una prueba o un entregable | D-01 a D-05 | 5 |
| **Corrige** | Hay que cambiar código, documentos o informe | D-06 a D-45 | 40 |
| **Texto viejo** | Sin efecto. Se pueden decidir todas juntas | D-46 a D-54 | 9 |
| | | **Total** | **54** |

## Cómo leerlo y cómo decidir

- Las citas `ruta:línea` son del commit auditado. `#N` enlaza un issue o uno de sus comentarios. En las citas textuales se quitaron las negritas.
- Para decidir una entrada, reemplazar `_pendiente_` por la fuente que vale y el cambio que implica. Alcanza con «Se acepta la recomendación» o con «Vale X, porque…».
- Si ya hay una decisión escrita en la spec o en un issue, la recomendación la cita. Igual queda en `_pendiente_`, para que el equipo la confirme.
- Los agentes no avanzan mientras quede una entrada en `_pendiente_`.
- **Aplicado en** enlaza lo que cambió por la decisión. Lo suma [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61), salvo en D-07, D-11 y D-12: ahí se agregó después, cuando [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50) y [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57) ya las habían aplicado. Sin esa línea, la decisión no cambia ningún documento, vale solo para el informe ([#63](https://github.com/Nicolas725/blue-journey-utn/issues/63)) o la aplica el ticket que nombra.
- **En la misma parada se decide el control de nombres de [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50)**, con los 5 puntos de su [comentario de detalle](https://github.com/Nicolas725/blue-journey-utn/issues/50#issuecomment-7968987927). Está ligado a D-07 y D-08.
- **Entradas que dependen entre sí:** D-04 con D-49; D-07 con D-08. Las demás dependencias están dichas en cada entrada.

## Bloquea

### D-01 · El informe técnico obligatorio no existe
- **Impacto:** Bloquea
- **Qué dice cada fuente:** `docs/consignas_y_referencias/Entrega_final_SCEU.md:35`: «Informe Técnico Obligatorio (15 a 20 carillas, en PDF o DOCX)» · `docs/consignas_y_referencias/Entrega_final_SCEU.md:24`: «método concreto de trabajo con la IA», que la consigna pone en el núcleo de la entrega · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:169`: «Redactar el Informe Técnico (15–20 carillas)», sin marcar. En `docs/entregas/entrega_2/` solo está la hoja de ruta.
- **Qué afecta:** el entregable obligatorio, incluida la Ficha Técnica de la Entrega 2. También §10 (trabajo con la IA): lo que hay escrito es un plan (`docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:189`) e instrucciones para agentes en `docs/agents/`.
- **Recomendación:** vale la consigna. El trabajo ya está previsto en [#63](https://github.com/Nicolas725/blue-journey-utn/issues/63), así que no hay que elegir entre fuentes: alcanza con confirmarlo. Para §10 conviene elegir antes algunos casos concretos y enlazables, porque [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) le da 0,75 carillas y la consigna lo trata como parte central.
- **Decisión del equipo:** No es una discrepancia: el informe es trabajo pendiente y se hace en [#63](https://github.com/Nicolas725/blue-journey-utn/issues/63). La sección 10 describe el workflow completo de skills, desde `wayfinder` hasta la implementación, la revisión y la auditoría, con enlaces a lo que dejó cada paso y dónde decidió una persona. Pasa de 0,75 a 1 carilla.

### D-02 · El informe se pide en PDF o DOCX, y la spec termina en un Google Doc
- **Impacto:** Bloquea
- **Qué dice cada fuente:** `docs/consignas_y_referencias/Entrega_final_SCEU.md:35`: «en PDF o DOCX» · `docs/consignas_y_referencias/Resumen_Clase_8.md:63`: «documento (`.docx` o `.pdf`)» · [#8, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/8#issuecomment-7663467375): «PDF exportado desde ese DOCX» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), etapa 3: «Google Doc como formato final». Ningún paso de su etapa 6 exporta el archivo.
- **Qué afecta:** el entregable obligatorio, la etapa 6 de [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) y [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61).
- **Recomendación:** que valga la consigna sin descartar el Google Doc: maquetar ahí, exportar a PDF o DOCX, contar las carillas en el archivo exportado y entregar ese. Cumple las dos fuentes y solo suma un paso a la etapa 6. El Google Doc ya es una decisión escrita ([#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) y [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61)); lo que falta decidir es la exportación.
- **Decisión del equipo:** Se acepta la recomendación. El informe se maqueta en Google Docs y se entrega exportado a PDF. Las 15 a 20 carillas se cuentan en ese PDF. La etapa 6 de [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) suma el paso de exportarlo y revisarlo.
- **Aplicado en:** [hoja de ruta, sección 2](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#2-qué-debemos-entregar-formato-oficial) y [hoja de ruta, sección 6](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#6-qué-construimos-y-probamos).

### D-03 · La consigna pide incluir el bootstrap y 2 `SKILL.md`, y la spec los describe y enlaza
- **Impacto:** Bloquea
- **Qué dice cada fuente:** `docs/consignas_y_referencias/Entrega_final_SCEU.md:35`: «Debe incluir la Ficha Técnica de Entrega 2, el diseño lógico completo (diagramas, contratos JSON/Pydantic, `AGENT_BOOTSTRAP.md`, mínimo 2 `SKILL.md`» · [#8, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/8#issuecomment-7663467375): «Las 2 `SKILL.md` y el `AGENT_BOOTSTRAP.md` van completos» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), §6: «descripción breve de las 3 skills y del bootstrap, cada una con el enlace a su archivo».
- **Qué afecta:** §6 del informe. El repo es privado: quien no pueda abrir el enlace se queda sin ese contenido (ver D-04).
- **Recomendación:** transcribir al menos 2 `SKILL.md` y poner un extracto fiel del bootstrap, con enlace a los originales. «Incluir» admite dos lecturas y esta cubre las dos. Por cantidad de palabras, las dos `SKILL.md` ocuparían unas 2,5 carillas; §6 tiene 2 y la estructura suma 18,5 de 20. El bootstrap completo no entra sin recortar otra sección. Si se prefiere solo enlazar, conviene dejarlo decidido acá: [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) rechaza el informe si falta algo de la consigna, «salvo que el equipo haya decidido otra cosa en el registro».
- **Decisión del equipo:** Se acepta la recomendación. La sección 6 transcribe completas `recommend_albums` y `add_to_library`, en su versión final, y describe `remove_from_library`. Del `AGENT_BOOTSTRAP.md` va un extracto fiel. Todos llevan enlace al original. La sección pasa de 2 a 3 carillas.

### D-04 · El enlace al repo no lleva al prototipo
- **Impacto:** Bloquea
- **Qué dice cada fuente:** `docs/consignas_y_referencias/Entrega_final_SCEU.md:36`: «Paquete Técnico / Programa (en `.zip` o enlace a GitHub / GitLab)» · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:172`: «repositorio GitHub reproducible» · consulta a GitHub (22/12/2026): repo privado, rama por defecto `main` y ningún tag. `git ls-tree -r origin/main` no tiene `app/`, `frontend/`, `db/`, `scripts/`, `tests/` ni `docs/pruebas/` · [#32, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/32#issuecomment-7935640074): «Falta llevar `dev` a `main`».
- **Qué afecta:** el Paquete Técnico y todos los enlaces del informe. La etapa 6 de [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) ya prevé el tag `entrega-2` y compartir el repo, pero ningún paso cambia lo que muestra `main`.
- **Recomendación:** llevar `dev` a `main` antes de crear el tag. Es lo que ya anticipaba [#32](https://github.com/Nicolas725/blue-journey-utn/issues/32), y además pone al día los enlaces de los tickets a `main` (ver D-49). La alternativa es cambiar la rama por defecto a `dev`. Falta definir también cómo entra el docente: con una invitación, haciendo público el repo o con un `.zip` del commit.
- **Decisión del equipo:** `dev` pasa a ser la rama por defecto y `main` se borra. El tag `entrega-2` se crea sobre el commit de `dev` que se entrega. El repo sigue privado: se entrega el enlace y se invita al docente cuando el equipo lo indique. No se exporta un `.zip`.
- **Aplicado en:** [hoja de ruta, sección 2](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#2-qué-debemos-entregar-formato-oficial) y [hoja de ruta, sección 6](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#6-qué-construimos-y-probamos).

### D-05 · La Prueba 4 no muestra un segundo proveedor real
- **Impacto:** Bloquea
- **Qué dice cada fuente:** `docs/pruebas/PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md:140`: «Se rotó de `mock429` a `groq`, y contestó `groq`» · `docs/pruebas/PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md:1`: «varios proveedores LLM» · [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57): «demuestra el mecanismo, pero no que un segundo proveedor real pueda atender una vuelta» · [#41, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/41#issuecomment-7935629972): «OpenRouter, Hugging Face y Ollama se probaron solo con servidores simulados».
- **Qué afecta:** Prueba 4 (20 puntos), `docs/contratos.md:672`, `README.md:60`, `AGENT_BOOTSTRAP.md:60`, y §8 y §9 del informe. El mecanismo de rotación sí está demostrado, y la consigna pide el «esquema de fallback» (`docs/consignas_y_referencias/Entrega_final_SCEU.md:31`). El riesgo está en presentar varios proveedores cuando contestó uno solo.
- **Recomendación:** aplicar lo ya decidido en [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57): «OpenRouter es el fallback real de Groq». [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) también lo exige para dar la entrega por terminada. Hay que actualizar contratos, README y bootstrap, y decir en el reporte que el `429` es simulado. Hoy solo lo sugiere el nombre `mock429`.
- **Decisión del equipo:** Se acepta la recomendación. Se resuelve en [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57), que ya está definido: OpenRouter es el fallback real de Groq y la Prueba 4 lo muestra contestando.

## Corrige

### D-06 · El MCP acepta una confirmación sin saber si el Oyente aprobó
- **Impacto:** Corrige
- **Qué dice cada fuente:** `GLOSSARY.md:16`: «Solo cambia mediante una Propuesta aprobada por ese Oyente» · `docs/consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md:114`: «una tool de confirmación que solo persiste si recibe approved=true» · `app/mcp_server/server.py:111`: «confirm_add_to_library(context: Context, proposal_id: ProposalId, reviewed_by: str)», sin `approved` · `docker-compose.yml:48`: «127.0.0.1:${MCP_PORT:-8001}:8001», el puerto queda abierto en la máquina.
- **Qué afecta:** las afirmaciones absolutas de las Pruebas 1 y 3, y §4, §7 y §11 del informe. Por la webapp y la API el freno se cumple: `interrupt()` está en `app/agent/library_change.py:108`. **Lo demás se dedujo del código y de los tests, no se ejecutó:** con el agente encendido, un programa de la misma máquina podría proponer y confirmar en nombre de un Oyente, y la auditoría lo guardaría como aprobado.
- **Recomendación:** mantener la regla como regla de la aplicación y declarar el límite en §11: el MCP confía en quien lo llama, y el prototipo es local. Si se prefiere cerrarlo, sumar `approved` acerca la Tool a la guía, pero no impide la llamada directa. Para eso hace falta una credencial entre `api` y `mcp`, o no publicar el puerto, y los scripts de prueba lo usan.
- **Decisión del equipo:** Se acepta la recomendación: el código no cambia. El freno HITL vale para el agente y la webapp. El prototipo es local y no autentica, así que la API y el MCP confían en quien los llama. Se aclara en los contratos y se declara en §11, con el login como línea futura. El informe no afirma que sea imposible escribir sin aprobación.
- **Aplicado en:** [contratos §6](../../contratos/aprobacion-y-patch.md#hasta-dónde-llega-el-freno) y [contratos §2](../../contratos/modelo-y-oyentes.md#2-oyentes-y-selector-de-oyente).

### D-07 · Explicaciones que no cumplen las reglas de la skill
- **Impacto:** Corrige
- **Qué dice cada fuente:** `skills/recommend_albums/SKILL.md:46`: «Do not describe how an album sounds unless the evidence says so» · `docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md:79`: «mantiene la energía de la sesión de 1959 y ofrece un nuevo lenguaje armónico» · `docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md:136`: «La conexión documental destaca su salida de la banda de Miles y la creación de un sonido más íntimo y lírico», cuando el `detail` que recibió solo dice «armó el trío con Scott LaFaro y Paul Motian» (`docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md:144`) · `skills/recommend_albums/SKILL.md:47`: «briefly explain every technical term you use», para un Oyente `beginner` como `ariel` (`app/seed.py:15`), que recibe «un disco modal» sin más aclaración (`docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md:42`).
- **Qué afecta:** Prueba 2 y §6, §9 y §11 del informe. El caso de la línea 136 es el más serio: le atribuye a la fuente algo que no dice. El veredicto no lo ve, porque el validador no mira el contenido (`docs/contratos.md:342`).
- **Recomendación:** que valga la skill. Reforzar las dos instrucciones antes de generar la evidencia nueva y declarar el límite en §11, sin usar esos extractos en el informe ni editar la evidencia a mano. Se decide junto con el **control de nombres de [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50)**: su [comentario de detalle](https://github.com/Nicolas725/blue-journey-utn/issues/50#issuecomment-7968987927) aclara que no frena estas frases y deja la pregunta abierta en el punto 4. La regla de los términos técnicos no figura en ese issue y conviene sumarla.
- **Decisión del equipo:** Vale la skill. Se refuerzan sus reglas sobre atribuir a la fuente, describir el sonido y explicar términos técnicos, y se construye el control de nombres. Las dos cosas se hacen en [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50), antes de regenerar la evidencia. Lo que el control no frena se declara en §11, y el informe no usa esos extractos.
- **Aplicado en:** [`recommend_albums/SKILL.md`](../../../skills/recommend_albums/SKILL.md), reglas 3, 5 y 6, y [contratos §5](../../contratos/cowork-y-llm.md#5-salida-estructurada-del-llm), control de nombres. Lo hizo [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50).

### D-08 · «0% de datos inventados» no se cumple ni se midió
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:43`: «0% de datos inventados; abstención fundamentada cuando falta sustento» · [#32, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/32#issuecomment-7935640074): «lo redacta el modelo y a veces afirma un dato falso» · [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50): «ubicó a Cannonball Adderley en *Blue Train*, donde no tocó» · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:15`: «validarla en código alcanza», que es el motivo escrito para reemplazar al Critic.
- **Qué afecta:** §3, §8 y §11 del informe, y el ADR 0003. No hay ninguna medición en el repo ni en los issues.
- **Recomendación:** separar dos partes. Los `album_id`, la evidencia y los enlaces los pone el código a partir del Catálogo semilla; el texto de `explanation` no está garantizado. Decirlo así en §3 o §11, no informar un porcentaje sin medirlo y corregir la frase del ADR. Depende de lo que se decida en la misma parada sobre el **control de nombres de [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50)**: si se construye, reduce los casos, pero no permite prometer 0%. Ver también D-07.
- **Decisión del equipo:** Se acepta la recomendación. El informe presenta «0% de datos inventados» y «100% de afirmaciones con fuente» como metas de la Entrega 1 que no se cumplen del todo. Explica que los discos, la evidencia y los enlaces los garantiza el código, y que el texto de la explicación no está garantizado. No da un porcentaje sin medir; puede citar la medición de [#50](https://github.com/Nicolas725/blue-journey-utn/issues/50) con su alcance. Se corrige la frase del ADR 0003.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026).

### D-09 · La Prueba 1 afirma que tres escrituras no tienen endpoint, y la corrida no lo comprueba
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md:16`: «No existe ningún endpoint que la haga», y lo mismo en las dos filas siguientes · `scripts/proof_1_zero_blind_buttons.py:87-96` solo prueba `POST` y `DELETE` sobre `/api/library`; la tabla es un texto fijo (`scripts/proof_1_zero_blind_buttons.py:12-26`).
- **Qué afecta:** Prueba 1. La afirmación es cierta en el código: fuera de `/cowork/*`, los únicos `POST` son los dos simuladores de `DEMO_MODE` (`app/api/demo_llm.py:23` y `app/api/demo_llm.py:29`). El reporte tampoco dice que la haya comprobado: manda a los pasos 2 y 3 para lo que sí se pidió (`docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md:20`).
- **Recomendación:** que la prueba lea `/openapi.json` y verifique que solo `/cowork/*` acepta métodos distintos de `GET`. Cubre las tres filas y cualquier Botón ciego futuro. Los simuladores no aparecen ahí, y el reporte debería decirlo.
- **Decisión del equipo:** «Corregir preferencias», «resolver discrepancias» y «publicar en el catálogo» quedan fuera del alcance. No se escribe su diseño. La tabla de la Prueba 1 muestra solo agregar y quitar, con una frase sobre las otras tres. La prueba comprueba que solo las operaciones del agente aceptan cambios y que la API solo tiene permiso de lectura sobre los datos de la aplicación. Resuelve también D-15.
- **Aplicado en:** [hoja de ruta, sección 4](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#4-decisiones-tomadas-1012) y [hoja de ruta, sección 7](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#7-fuera-de-alcance-de-la-entrega-2).

### D-10 · La guía pide un registro inmutable, y el MCP puede modificar `audit_log`
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md:121`: «cada ciclo Co-Work debe dejar un registro inmutable y verificable» · `db/init/30-grants.sql:6`: «GRANT INSERT, UPDATE ON personal_library, proposals, audit_log TO bj_mcp;» · `tests/test_database_roles.py:67-69` fija ese permiso, y `db/init/20-schema.sql:105-117` no tiene ningún trigger que lo limite.
- **Qué afecta:** Prueba 4 y cualquier frase del informe que llame inmutable a la auditoría. El código solo inserta filas (`app/mcp_server/audit.py:7-16`), así que el `UPDATE` sobra.
- **Recomendación:** quitarle a `bj_mcp` el `UPDATE` sobre `audit_log` y ajustar el test. Es un cambio chico que hace cierta la frase. Obliga a recrear la base local. Si no se hace, el informe debería decir «solo se agregan filas», no «inmutable».
- **Decisión del equipo:** Se acepta la recomendación. Se le quita al MCP el permiso de modificar `audit_log` y se ajusta el test. El informe dice que la aplicación solo puede agregar registros, no modificarlos ni borrarlos. El ticket incluye el comando para actualizar una base ya creada sin perder datos.
- **Aplicado en:** [contratos §1, permisos](../../contratos/modelo-y-oyentes.md#permisos-por-rol). El permiso y su test los cambia [#75](https://github.com/Nicolas725/blue-journey-utn/issues/75).

### D-11 · Qué proveedor contestó se deduce, no queda registrado
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/pruebas/PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md:140`: «y contestó `groq`» · `scripts/proof_4_traceability_fallback.py:71`: «all(rotation == expected for rotation in rotations)», que solo compara las rotaciones · `app/agent/graph.py:133` cierra la vuelta solo con «{"album_ids": album_ids}» · `docs/contratos.md:472` nombra «el proveedor LLM» entre lo que puede ir en `detail`.
- **Qué afecta:** Prueba 4 y la trazabilidad en §8 y §9. La deducción es válida: si Groq hubiera fallado, habría otra rotación o un `503`. Los contratos tampoco se incumplen, porque el proveedor sí queda en `LLM_FALLBACK`. Pero en una vuelta sin rotación la auditoría no dice quién contestó.
- **Recomendación:** registrar proveedor y modelo en el evento que cierra la vuelta, junto con [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57) (ver D-05): ahí importa demostrar que contestó OpenRouter. Si no se hace, cambiar el texto de la verificación.
- **Decisión del equipo:** Cada respuesta de un proveedor de IA queda en `audit_log` con un evento propio, que lleva proveedor, modelo y tokens de entrada y de salida. La Prueba 4 lo usa para mostrar quién contestó, en vez de deducirlo. Se hace en [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57).
- **Aplicado en:** [contratos §10](../../contratos/errores-y-auditoria.md#etapas-stage), etapa `LLM_ANSWERED`, y [contratos §13](../../contratos/webapp-y-pruebas.md#prueba-4--trazabilidad-punta-a-punta-failover-multi-proveedor-y-anti-leak-proof_4_traceability_fallbackpy), Prueba 4. Lo hizo [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57).

### D-12 · Quedarse sin saldo (`402`) corta la cadena
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md:123`: «Si un proveedor agota cuota o falla la red, el router conmuta al siguiente» · `docs/contratos.md:457`: «`400`, `401`, `402` o cualquier otro `4xx`», «corta» · `docs/research/proveedores-llm-openai-compatibles.md:150`: Hugging Face, al quedarse sin créditos, «probablemente `402`», sin verificar.
- **Qué afecta:** Prueba 4, contratos §9 y §8 del informe. Con un proveedor sin crédito, la vuelta termina en `503` aunque quede otro disponible. La cuota agotada (`429`) sí rota.
- **Recomendación:** hay una decisión escrita: [#41](https://github.com/Nicolas725/blue-journey-utn/issues/41) pide que ante `402` «no se rota a ciegas», y [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57) dice que `401` y `402` «cortan la cadena a propósito». Conviene mantenerla y explicarla en §8, porque rotar taparía un problema que alguien tiene que arreglar. Si se quiere seguir la guía al pie de la letra, se puede rotar solo ante `402`, con una `cause` propia.
- **Decisión del equipo:** Ante un `402` (sin saldo) se pasa al siguiente proveedor. Queda en `audit_log` con un motivo propio y como error en el log del servidor. Los demás errores de configuración, como una clave inválida, siguen cortando la cadena. Cambia lo decidido en [#41](https://github.com/Nicolas725/blue-journey-utn/issues/41) y se hace en [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57).
- **Aplicado en:** [contratos §9](../../contratos/errores-y-auditoria.md#cuándo-se-rota-de-proveedor). Lo hizo [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57).

### D-13 · Ollama queda último por un motivo que ya no vale, y 20 s pueden no alcanzarle
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#5, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/5#issuecomment-7589405932): «porque Ollama en CPU es muy lento para encadenar tools. Hay que justificarlo en el informe» · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:13` descarta ese encadenado: «ReAct con tool calling nativo» · `docs/research/proveedores-llm-openai-compatibles.md:77`: «Ollama en CPU necesita más, unos 60–90 s» · `docs/contratos.md:453`: «Más de 20 s (`LLM_TIMEOUT_SECONDS`)» rota, igual para todos. `.env.example:19` ya lo avisa.
- **Qué afecta:** §8 (por qué ese orden) y §11. La guía trae el orden inverso (`docs/consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md:136`). La velocidad de Ollama no se midió ([#53](https://github.com/Nicolas725/blue-journey-utn/issues/53)).
- **Recomendación:** mantener el orden y cambiar el motivo por lo que tiene respaldo: Groq es gratuito, acepta el esquema estricto y es el único probado en vivo. No presentar a Ollama como respaldo probado: decir en §11 que sin GPU puede no llegar a contestar.
- **Decisión del equipo:** Se mantiene el orden y se cambia el motivo: Groq es gratuito, respeta el formato pedido y está probado con el servicio real. En §11 se dice que Ollama no se probó y que, sin GPU, puede no llegar a contestar dentro de los 20 segundos.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026).

### D-14 · «Se comporta igual con cualquier proveedor»
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:9`: «la vuelta se comporta igual con cualquier proveedor que la atienda» · `docs/contratos.md:462`: «`openrouter`, con su modelo `:free` por defecto, no garantiza un schema» · [#53](https://github.com/Nicolas725/blue-journey-utn/issues/53): «Solo Groq se probó con el servicio real».
- **Qué afecta:** el argumento central contra ReAct en §8 y el ADR 0003.
- **Recomendación:** escribir que el contrato de salida y el validador son los mismos con todos, y que respetar la forma depende del modelo. El argumento sigue en pie sin prometer de más. Actualizarlo con lo que muestre [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57) (ver D-05).
- **Decisión del equipo:** Se corrige la frase del ADR 0003 y no se usa en el informe. Lo que es igual con todos los proveedores es el formato pedido y el validador; que el modelo lo respete depende de cada uno. Se completa con lo que muestre #57.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026). Incluye lo que mostró [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57).

### D-15 · «Corregir preferencias» y «resolver discrepancias» figuran como diseñadas, sin diseño escrito
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md:16`: «Solo diseñada: Propuesta con aprobación», igual que la fila siguiente · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:112`: «Diseño proponer/confirmar en papel» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), §3, pide el «diseño proponer/confirmar de «corregir preferencias» y «resolver discrepancias»». Se volvieron a buscar los dos nombres en todo el repo: fuera de la Entrega 1 solo están en la hoja de ruta, la Prueba 1 y su script.
- **Qué afecta:** §3 del informe y la tabla de escrituras de la Prueba 1. Quien redacte no tiene de dónde sacarlo.
- **Recomendación:** escribir un diseño mínimo antes de redactar: qué se selecciona, qué skill y Tools, un ejemplo de diff y quién aprueba. Así «Solo diseñada» pasa a ser cierto. El equipo tiene que definir quién aprueba un cambio en el catálogo compartido, que no es de ningún Oyente.
- **Decisión del equipo:** «Corregir preferencias», «resolver discrepancias» y «publicar en el catálogo» quedan fuera del alcance. No se escribe su diseño. La tabla de la Prueba 1 muestra solo agregar y quitar, con una frase sobre las otras tres. La prueba comprueba que solo las operaciones del agente aceptan cambios y que la API solo tiene permiso de lectura sobre los datos de la aplicación. Es la misma decisión que D-09.
- **Aplicado en:** [hoja de ruta, sección 4](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#4-decisiones-tomadas-1012) y [hoja de ruta, sección 7](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#7-fuera-de-alcance-de-la-entrega-2).

### D-16 · Frases absolutas sobre cuándo cambian los datos
- **Impacto:** Corrige
- **Qué dice cada fuente:** `GLOSSARY.md:20`: «se carga una única vez al instalar el prototipo» · `docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md:18`: «el Catálogo semilla se carga una sola vez, al instalar» · `README.md:25`: «El seed se puede repetir» · `docs/contratos.md:79`: «repetirlo actualiza el Catálogo semilla» · `GLOSSARY.md:16`: «Solo cambia mediante una Propuesta», aunque el seed precarga dos discos (`docs/contratos.md:79`) y cada prueba reinicia la Biblioteca personal de `ariel` (`docs/contratos.md:622`).
- **Qué afecta:** el glosario, la tabla de la Prueba 1 y §3 y §4 del informe. No hay un Botón ciego: ningún control de la webapp dispara estas escrituras. Las hace una persona desde la terminal.
- **Recomendación:** decir que el Catálogo semilla «se carga con un script de instalación, que se puede repetir, y no cambia mientras se usa la aplicación». Mantener la regla de la Biblioteca personal, que describe el dominio, y nombrar en el informe las dos excepciones. En la Prueba 1 el texto se cambia en el script, no en la evidencia.
- **Decisión del equipo:** El Catálogo semilla «se carga con un script de instalación, que se puede repetir, y no cambia mientras se usa la aplicación». La regla de la Biblioteca personal se mantiene, y el informe nombra las dos excepciones. En la Prueba 1 el texto se corrige en el script, no en la evidencia.
- **Aplicado en:** [glosario](../../../GLOSSARY.md#personas-y-colecciones) y [hoja de ruta, sección 4](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#4-decisiones-tomadas-1012).

### D-17 · La ingesta de la Entrega 1, ¿era un Botón ciego?
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:80`: «El pipeline de ingesta de la Entrega 1 era un botón ciego» · `GLOSSARY.md:38`: «Un control de la interfaz que modifica datos o dispara una acción sin pasar por el agente» · `docs/pruebas/PRUEBA_1_ZERO_BLIND_BUTTONS.md:18` la da por «Eliminada», sin llamarla así.
- **Qué afecta:** §3, que lista los Botones ciegos eliminados y tiene que decir cuántos son.
- **Recomendación:** que valga el glosario: un Botón ciego eliminado (el alta inmediata) y una escritura automática eliminada (la ingesta). Conviene nombrar las dos, porque la consigna también habla de «scripts aislados» (`docs/consignas_y_referencias/Entrega_final_SCEU.md:28`).
- **Decisión del equipo:** Vale el glosario. El informe cuenta un Botón ciego eliminado (el alta inmediata) y una escritura automática eliminada (la ingesta).
- **Aplicado en:** [hoja de ruta, sección 3](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#3-diagnóstico-de-blue-journey-qué-ya-tenemos-vs-qué-nos-falta).

### D-18 · «Estado compartido» quiere decir dos cosas
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/consignas_y_referencias/Entrega_final_SCEU.md:29`: la selección «es leída desde el estado compartido» · `docs/consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md:50` llama «Estado Compartido» al envío de la selección con el pedido · `docs/contratos.md:98`: «El estado compartido es `GET /api/library`».
- **Qué afecta:** Prueba 2 y §4 y §5 del informe. El requisito se cumple: la selección vive en la webapp (`frontend/src/ListenerWorkspace.tsx:53`) y viaja en cada pedido (`frontend/src/ListenerWorkspace.tsx:114-119`). El problema es el nombre.
- **Recomendación:** ampliar la frase de los contratos: el estado compartido es la selección que llega con cada pedido más la Biblioteca personal. Tal como está, parece que la selección no se comparte.
- **Decisión del equipo:** El estado compartido es la selección que llega con cada pedido más la Biblioteca personal. Se corrige en los contratos.
- **Aplicado en:** [contratos §3](../../contratos/api-lectura.md#3-endpoints) y [hoja de ruta, sección 6](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#6-qué-construimos-y-probamos).

### D-19 · Las capturas: opcionales u obligatorias, y en qué carpeta
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/contratos.md:691`: «Las capturas de la webapp son opcionales y, si se incluyen en el informe, viven en `docs/entregas/entrega_2/informe/img/`» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), etapa 4: «4 capturas de la webapp real, en `docs/entregas/entrega_2/img/`» · [#62](https://github.com/Nicolas725/blue-journey-utn/issues/62) las pone como criterio de aceptación.
- **Qué afecta:** contratos §13, [#62](https://github.com/Nicolas725/blue-journey-utn/issues/62) y §9 del informe. Hoy toda la evidencia la generan scripts y no hay ninguna captura.
- **Recomendación:** que valga la spec, que es posterior y ya no usa la carpeta `informe/`. Corregir los contratos: este cambio no figura entre las decisiones que ya lista [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61).
- **Decisión del equipo:** Vale la spec [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58): 4 capturas obligatorias de la webapp real, en `docs/entregas/entrega_2/img/`. Se corrigen los contratos.
- **Aplicado en:** [contratos §13](../../contratos/webapp-y-pruebas.md#formato-de-la-evidencia-en-docspruebas) y [hoja de ruta, sección 6](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#6-qué-construimos-y-probamos).

### D-20 · `.env.example` no nombra `MCP_ENABLED`
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/consignas_y_referencias/Entrega_final_SCEU.md:28`: «desactivar el agente (`MCP_ENABLED=false`)» · `docker-compose.yml:46`: «MCP_ENABLED: ${MCP_ENABLED:-true}» · `.env.example:30` trae `DEMO_MODE`, pero en todo el archivo no está `MCP_ENABLED`.
- **Qué afecta:** el Paquete Técnico y la Prueba 1. El README sí explica la variable (`README.md:45`).
- **Recomendación:** agregarla comentada, con su valor por defecto: es la variable que nombra la consigna. `PROOF_LLM_PAUSE_SECONDS` (`README.md:66`) no debería ir ahí: el script la lee solo de la terminal (`scripts/proof_kit/proof.py:191`), así que en `.env` no tendría efecto.
- **Decisión del equipo:** Se agrega `MCP_ENABLED` a `.env.example`, comentada y con su valor por defecto (`true`). Se coordina con las retros: [#72](https://github.com/Nicolas725/blue-journey-utn/issues/72) crea el verificador de variables y la deja como excepción con referencia a esta entrada. Según [#64](https://github.com/Nicolas725/blue-journey-utn/issues/64), [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61) agrega la variable y retira la excepción.
- **Aplicado en:** [`.env.example`](../../../.env.example) y [`scripts/check_env_vars.py`](../../../scripts/check_env_vars.py), sin la excepción.

### D-21 · Después de un error al aprobar, la Propuesta puede no seguir pendiente
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#42](https://github.com/Nicolas725/blue-journey-utn/issues/42): «el error aparece dentro del modal y la Propuesta sigue pendiente» · `docs/contratos.md:385`: «pudo haber guardado el cambio sin que la API se entere» · `docs/contratos.md:599`: con `proposal_already_resolved` o `unknown_proposal`, «el modal se cierra».
- **Qué afecta:** contratos §6 y §12, [#52](https://github.com/Nicolas725/blue-journey-utn/issues/52), y §7 y §11 del informe.
- **Recomendación:** hay una decisión escrita en [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) y [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61): se acepta el comportamiento actual como interpretación de la historia 29 de [#32](https://github.com/Nicolas725/blue-journey-utn/issues/32). Falta asentarla en los contratos, con los dos errores que sí cierran el modal, y cerrar [#52](https://github.com/Nicolas725/blue-journey-utn/issues/52).
- **Decisión del equipo:** Se acepta el comportamiento actual. Se escribe en los contratos, con los dos errores que cierran el modal, y se cierra [#52](https://github.com/Nicolas725/blue-journey-utn/issues/52). Lo hace [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61).
- **Aplicado en:** [contratos §6](../../contratos/aprobacion-y-patch.md#cuando-no-se-sabe-si-la-decisión-se-aplicó) y [contratos §12](../../contratos/webapp-y-pruebas.md#12-webapp-qué-pedido-emite-cada-control).

### D-22 · Dos roles de PostgreSQL o tres, y la credencial que recibe `api`
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/adr/0002-mcp-proceso-aparte-unico-escritor.md:3`: «Lo reforzamos con dos roles de PostgreSQL» · [#7, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/7#issuecomment-7680946942): «3 roles (`bj_admin` + `bj_mcp` + `bj_api`)» · `docs/contratos.md:50`: «El contenedor `api` recibe `DATABASE_URL_ADMIN` (`bj_admin`) porque ahí se corre el seed».
- **Qué afecta:** ADR 0002 y el argumento de §4 sobre el único escritor. La API no usa esa conexión, pero el contenedor donde corre tiene la credencial.
- **Recomendación:** agregar `bj_admin` y esta salvedad al ADR. La separación de roles protege de un error, no de código que lea esa variable. Si se quiere cerrar del todo, el seed puede correr en un servicio aparte de Compose.
- **Decisión del equipo:** Se agregan al ADR 0002 el rol `bj_admin` y la aclaración de que el contenedor de la API tiene su credencial, aunque la API no la usa. El código no cambia.
- **Aplicado en:** [ADR 0002, actualización](../../adr/0002-mcp-proceso-aparte-unico-escritor.md#actualización-24122026).

### D-23 · Los contratos no registran el permiso de borrar que sumó «quitar»
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/contratos.md:48`: «los permisos y los slugs `TEXT` quedan igual» que en [#7](https://github.com/Nicolas725/blue-journey-utn/issues/7), donde `bj_mcp` tiene «`SELECT, INSERT, UPDATE`» · `db/init/30-grants.sql:7`: «GRANT DELETE ON personal_library TO bj_mcp;» · [#32](https://github.com/Nicolas725/blue-journey-utn/issues/32), «Further Notes»: «`bj_mcp` requiere explícitamente permiso `DELETE` únicamente sobre `personal_library`».
- **Qué afecta:** contratos §1 y la matriz de permisos, si el informe la muestra.
- **Recomendación:** vale [#32](https://github.com/Nicolas725/blue-journey-utn/issues/32), que es lo construido y probado. Poner la matriz vigente en los contratos, para no tener que reconstruirla desde tickets cerrados.
- **Decisión del equipo:** Vale lo construido. Se pone en los contratos la tabla de permisos vigente, con el cambio de D-10.
- **Aplicado en:** [contratos §1, permisos](../../contratos/modelo-y-oyentes.md#permisos-por-rol).

### D-24 · El ADR 0003 dice que la consigna acepta un router por reglas
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:14`: «La consigna acepta las dos variantes» · `docs/consignas_y_referencias/Entrega_final_SCEU.md:18`: «combinando un SLM rápido como enrutador y fallback automático ante errores» · `docs/consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md:50`: «Un enrutador liviano (reglas deterministas o un SLM rápido».
- **Qué afecta:** ADR 0003 y la justificación del recorte del Router SLM en §8.
- **Recomendación:** mantener el router por reglas y corregir la cita: quien acepta las dos variantes es la guía. En el informe, reconocer que la consigna nombra un SLM, para que el recorte se lea como una decisión.
- **Decisión del equipo:** Se mantiene el router por reglas y se corrige la cita: lo acepta la guía. El informe reconoce que la consigna nombra un SLM y explica por qué no lo usamos.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026).

### D-25 · El ADR 0003 quedó atrás en cuatro detalles
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:14`: «Con dos skills, las reglas alcanzan», y `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:22` da la temperatura de solo dos · `docs/contratos.md:508` define la tercera, `remove_from_library`, también con temperatura 0 · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:20`: Abstención «en tres casos», contra los cinco motivos de `docs/contratos.md:291-295` · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:15`: «hasta 8 candidatos de `album_relations`», contra cinco tipos de conexión en `docs/contratos.md:543-547` · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:6`: «la Tool elegida», cuando el código arma el nombre a partir de la skill (`app/agent/library_change.py:100`).
- **Qué afecta:** ADR 0003, y §4, §6 y §8 si se redactan desde ahí. El último punto es una ambigüedad más que un error: el ADR no dice quién elige la Tool.
- **Recomendación:** que valgan los contratos y el código, y agregar una nota al ADR sin borrar la decisión original, como pide [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61). El argumento a favor de las reglas se sostiene con tres skills. Sobre la Tool, aclarar que el modelo elige álbumes y redacta, y el código deriva la Tool.
- **Decisión del equipo:** Valen los contratos y el código. El ADR 0003 suma la tercera skill, `remove_from_library`, con su temperatura (0), porque existe y se usa. Los demás detalles se corrigen con una nota, sin borrar la decisión original. Se aclara que el modelo elige álbumes y redacta, y que el código decide la Tool.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026).

### D-26 · No todos los Hard Stops quedan en la auditoría
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:19`: «registrados en la auditoría cuando se activan», sobre una lista de cinco límites · `docs/contratos.md:489`: `HARD_STOP` lleva solo «`limit`: `TURN_TIMEOUT_SECONDS`», y se registra en un único lugar (`app/api/cowork.py:94`) · `app/agent/candidates.py:42` recorta a 8 candidatos sin dejar un evento.
- **Qué afecta:** ADR 0003, Prueba 4 y §8.
- **Recomendación:** que valgan los contratos. Corregir el ADR y contar en el informe qué deja cada límite: el tiempo por proveedor, un `LLM_FALLBACK`; el tope de llamadas, un `VALIDATION_FAILED`; el recorte de candidatos y el tope de tokens, ningún evento propio.
- **Decisión del equipo:** Valen los contratos. Se corrige el ADR 0003 y el informe cuenta qué registro deja cada límite y cuáles no dejan ninguno.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026).

### D-27 · El Worst-Case Tokens prometido no está hecho, y la fórmula queda corta
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:24`: «el Worst-Case Tokens recalculado para el prototipo (2 llamadas × (prompt + 1.500 de salida))» · `docs/contratos.md:344`: la corrección es «el mismo pedido con un campo más, `correction: {rejected_answer, error}`», o sea un prompt más largo · `app/agent/llm.py:41`: «Rotar no cuenta como otra llamada».
- **Qué afecta:** §8 y ADR 0003. [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) también pide el número recalculado.
- **Recomendación:** usar dos números: el de la vuelta con corrección, `(P + S) + (P + R + E + S)`, y la aclaración de que cada rotación puede volver a mandar el prompt. P es el prompt, S la salida (1.500), R la respuesta rechazada y E el texto del error. Un test limita el pedido más largo a `6500 * 3` caracteres (`tests/test_recommend_albums.py:210`): sirve para estimar P, a 3 caracteres por token, y hay que decir que es una estimación.
- **Decisión del equipo:** El informe calcula el peor caso con la corrección incluida: pedido + respuesta, más pedido + respuesta rechazada + error + respuesta nueva. Aclara que es una estimación y que cada cambio de proveedor puede reenviar el pedido. Se corrige el ADR 0003 y se ajusta con los datos de [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57).
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026). Incluye los tokens medidos en [#57](https://github.com/Nicolas725/blue-journey-utn/issues/57).

### D-28 · Las reducciones de tokens prometidas no se midieron
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:45`: «Reducción ≥ 60% de tokens en worst-case respecto a un prompt monolítico sin memoria híbrida», y `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:232` agrega «≥ 80% debajo de un prompt monolítico multi-turno» · `app/agent/llm.py:122-129` manda los tokens solo al log del servidor. Ninguno de los 45 eventos de `docs/pruebas/audit_trace.jsonl` los guarda, y no hay con qué comparar.
- **Qué afecta:** §3 y §8 del informe.
- **Recomendación:** decir en §3 que el indicador no se midió y que la memoria híbrida con la que se comparaba no se construyó. Lo que sí tiene respaldo es que se envía una sola skill por vuelta.
- **Decisión del equipo:** El informe dice que la reducción de tokens no se midió y que la memoria híbrida no se construyó. Sí puede decir que se envía una sola skill por consulta.

### D-29 · Los límites de tiempo cambiaron sin un motivo escrito
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:206`: «≤ 25,0 s timeout global (5 s máx./API externa)» · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:19`: «20 s por proveedor (se rota al siguiente), 60 s por vuelta». Dice que el tope de 30.000 tokens ya no aplica, pero no menciona los 25 s · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:69` los sigue contando como fortaleza: «Hard Cap 30.000 tokens / 25 s».
- **Qué afecta:** §3 y §8 del informe.
- **Recomendación:** que valga el ADR, con una frase del equipo que explique el cambio. Un motivo posible, a confirmar: con 20 s por proveedor, 25 s casi no dejan lugar para rotar. Para la latencia hay datos propios en `docs/pruebas/audit_trace.jsonl`: 1,27 s y 1,05 s en las 2 Recomendaciones, y de 0,52 a 0,78 s en las 7 Propuestas. Son pocos casos y hay que recalcularlos con la evidencia nueva.
- **Decisión del equipo:** Vale el ADR 0003: 20 segundos por proveedor y 60 por consulta. El motivo es dejar tiempo para pasar a otro proveedor si el primero no contesta. Los tiempos medidos se toman de la evidencia nueva.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026) y [hoja de ruta, sección 3](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#3-diagnóstico-de-blue-journey-qué-ya-tenemos-vs-qué-nos-falta).

### D-30 · ReAct y el Critic: ¿siguen siendo el diseño del sistema completo?
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:24`: «El ReAct de 4 pasos y el Critic se mantienen como diseño del sistema completo» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), §8, pide «validador en lugar de Critic», y en §11 deja como líneas futuras solo «SLM y LoRA».
- **Qué afecta:** §4, §8 y §11. Sin una aclaración, el informe puede presentar como construido algo que solo está diseñado.
- **Recomendación:** mantener lo que dice el ADR y decirlo en una frase de §3 u §8: son el diseño de la Entrega 1 para el sistema completo, y el prototipo no los construye. Si el equipo ya no los sostiene ni como diseño, corregir el ADR.
- **Decisión del equipo:** El informe dice que ReAct y el Critic eran el diseño de la Entrega 1, que el prototipo no los construye, con qué los reemplaza y por qué no hicieron falta. ReAct: el recorrido de cada skill es fijo y conocido, así que alcanza con una llamada; varios pasos gastan de 3 a 5 llamadas, pueden repetirse o no terminar, y dependen de cómo cada proveedor maneja las tools. Critic: duplica las llamadas y su veredicto puede cambiar según el proveedor; un control en código da siempre el mismo resultado, con los límites que reconoce D-08. No se presentan como trabajo pendiente, y se ajusta la frase del ADR 0003 que los mantiene como diseño del sistema completo.
- **Aplicado en:** [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026) y [hoja de ruta, sección 3](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#3-diagnóstico-de-blue-journey-qué-ya-tenemos-vs-qué-nos-falta).

### D-31 · Piezas de la Entrega 1 que el informe no explicaría
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:49`: «un grafo visual de sesiones, comparadores de grabaciones», y `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:145-147` suma la caché de contexto y la memoria episódica · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:68` todavía cuenta «grafo de sesiones, comparador de grabaciones» como fortaleza · [#7, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/7#issuecomment-7680946942) prometió que la Capa Analizado «Queda documentada en el informe» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), §3, no pide nada de esto. Se volvieron a buscar esos términos en ADR, contratos, código e issues: salvo la Capa Analizado, ninguno tiene un motivo de descarte escrito.
- **Qué afecta:** §3 y §11 del informe.
- **Recomendación:** sumar a §3 una tabla corta, «qué prometía la Entrega 1 y qué pasó», con la Capa Analizado y el motivo que ya da [#7](https://github.com/Nicolas725/blue-journey-utn/issues/7). Los motivos que faltan los tiene que dar el equipo, para que quien redacte no los deduzca.
- **Decisión del equipo:** El informe suma a §3 una tabla corta con las cinco piezas de la Entrega 1 que no se construyeron y por qué no hicieron falta. Capa Analizado: pide partituras, datasets o permisos de audio, y ninguna de las 4 pruebas la necesita. Grafo visual de sesiones: el catálogo llega hasta el disco y no guarda cada sesión por separado; las conexiones se explican en cada Recomendación. Comparador de grabaciones: mismo motivo, no se guarda cada grabación por separado. Caché de contexto: cada consulta hace una sola llamada (dos si hay corrección) y carga una sola skill, así que hay poco que reutilizar. Memoria episódica: cada consulta es independiente, y lo que hay que recordar, la Biblioteca personal y las Propuestas, está en la base.
- **Aplicado en:** [hoja de ruta, sección 3](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#3-diagnóstico-de-blue-journey-qué-ya-tenemos-vs-qué-nos-falta).

### D-32 · Las conexiones de 2 saltos están construidas y probadas, pero no aparecen en la evidencia
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:44`: «Conexiones verificadas (obra → grabación → músico → sesión → estilo)» · [#7, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/7#issuecomment-7680946942) da el ejemplo «*Kind of Blue* → Coltrane → *A Love Supreme* → McCoy Tyner → *The Real McCoy*» · `tests/test_mcp_resources.py:109-117` comprueba que ese camino está en los datos · en `docs/pruebas/` no aparece ningún `bridge_musician`.
- **Qué afecta:** §3, §9 y cualquier ejemplo de cómo se conectan los discos. El ejemplo existe en los datos, pero el modelo no llega a recibirlo: *The Real McCoy* también comparte estilo con *Kind of Blue*, queda a 1 salto y en el puesto 11, y el corte es a 8 (cálculo propio sobre el seed, con la Biblioteca inicial).
- **Recomendación:** respaldar los 2 saltos con los tests y presentar el ejemplo como un camino del catálogo, no como una Recomendación entregada. Si se quiere evidencia, partir de *A Love Supreme* o *Sunday at the Village Vanguard*: según el mismo cálculo, son los únicos que dejan lugar para candidatos a 2 saltos.
- **Decisión del equipo:** El informe puede mostrar el ejemplo como un camino que existe en el catálogo, respaldado por los tests, y no como una Recomendación entregada.

### D-33 · Los contratos no dicen qué fuentes se aceptan para las relaciones
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#34](https://github.com/Nicolas725/blue-journey-utn/issues/34): «Cada `mbid`, crédito y `source_url` se verificó contra MusicBrainz» · [#34, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/34#issuecomment-7935621912): «Las 20 relaciones documentales citan Wikipedia (19) y Guitar Player (1)», cifras recontadas en `db/seed/seed_catalog.json` · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:97`: «con datos de MusicBrainz (CC0)».
- **Qué afecta:** contratos, [#51](https://github.com/Nicolas725/blue-journey-utn/issues/51), la hoja de ruta y §11.
- **Recomendación:** hay una decisión escrita en [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) y [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61): se aceptan Wikipedia y Guitar Player. Falta asentarla y aclarar que `CC0-1.0` vale para los álbumes, no para las relaciones. Queda sin responder la segunda pregunta de [#51](https://github.com/Nicolas725/blue-journey-utn/issues/51): si se conservan las dos relaciones cuya fuente conecta artistas y no discos.
- **Decisión del equipo:** Se aceptan Wikipedia y Guitar Player, y se conservan las dos relaciones entre artistas. Se escribe en los contratos, con la aclaración de que la licencia CC0 vale para los datos de los álbumes y no para las relaciones. [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61) cierra [#51](https://github.com/Nicolas725/blue-journey-utn/issues/51).
- **Aplicado en:** [contratos §1, fuentes](../../contratos/modelo-y-oyentes.md#fuentes-de-los-datos-del-catálogo-semilla) y [hoja de ruta, sección 4](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#4-decisiones-tomadas-1012).

### D-34 · Cuatro discos no coinciden con la fuente que enlaza su ficha
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#34, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/34#issuecomment-7935621912): «Se mantuvieron el título y el año de la spec donde MusicBrainz difiere: *Blue Train* 1957 (1958), *Speak No Evil* 1966 (1965), *Idle Moments* 1963 (1964) e *I Left My Blues in San Francisco* 1967» · `db/seed/seed_catalog.json:168`: «"year": 1957», y los otros tres en `db/seed/seed_catalog.json:348`, `db/seed/seed_catalog.json:391` y `db/seed/seed_catalog.json:498` · `frontend/src/AlbumDetailView.tsx:88`: «ver el disco en MusicBrainz». Consultado de nuevo el 22/12/2026, MusicBrainz da 1958, 1965, 1964 y 1969, y titula el último «Left My Blues in San Francisco».
- **Qué afecta:** el Catálogo semilla, la ficha del álbum y toda frase sobre «datos verificados».
- **Recomendación:** definir en los contratos si `year` es de grabación o de edición, corregir los que no cumplan y declarar en §11 los que se mantengan. Cambiar solo `year` y no los `id`, que llevan el año adentro y aparecen en tests y evidencia.
- **Decisión del equipo:** Los años y el título quedan como están. Vienen de la lista de 20 discos que el equipo definió en [#7](https://github.com/Nicolas725/blue-journey-utn/issues/7), antes de consultar MusicBrainz, y al cargar el catálogo se respetó esa lista. El informe no dice que todos los años coinciden con MusicBrainz.

### D-35 · Los resúmenes de los discos no tienen una fuente propia
- **Impacto:** Corrige
- **Qué dice cada fuente:** `db/init/20-schema.sql:16`: «source_url TEXT NOT NULL», una sola por álbum, y en los 20 es MusicBrainz · `db/seed/seed_catalog.json:415`: «NPR lo incluyó en su discoteca básica de jazz», un dato que no es crédito ni pista · [#34, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/34#issuecomment-7935621912) da el origen de los créditos y las relaciones, no el de los resúmenes. Tampoco está en los contratos ni en el commit que los cargó.
- **Qué afecta:** la ficha del álbum, el contexto que recibe el modelo, y §3 y §11. Los datos pueden ser correctos: lo que falta es con qué comprobarlos.
- **Recomendación:** anotar de dónde salió cada resumen o, si no se puede, declararlos texto editorial del equipo en los contratos y en §11.
- **Decisión del equipo:** Los resúmenes los redactó un agente de IA en español a partir de artículos de Wikipedia en inglés. Se acepta Wikipedia como fuente y se declara en los contratos y en §11. El enlace a MusicBrainz de la ficha respalda los datos del disco, no el resumen.
- **Aplicado en:** [contratos §1, fuentes](../../contratos/modelo-y-oyentes.md#fuentes-de-los-datos-del-catálogo-semilla) y [hoja de ruta, sección 4](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#4-decisiones-tomadas-1012).

### D-36 · La conexión por estilo enlaza a MusicBrainz, y los estilos los asignó el equipo
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/contratos.md:550`: «`source_url` es el de la relación en `documentary_relation`, y el del candidato en las demás» · `docs/pruebas/PRUEBA_2_SELECCION_Y_SKILL.md:70-71` muestra «Jazz modal» con un enlace a `musicbrainz.org` · [#34, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/34#issuecomment-7935621912): «La asignación de estilos es editorial».
- **Qué afecta:** la evidencia que ve el Oyente, §5, §9 y el indicador de trazabilidad de la Entrega 1: «100% de afirmaciones factuales con fuente» (`docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:42`).
- **Recomendación:** que en `same_style` la evidencia diga que es una clasificación de Blue Journey. Como mínimo, declararlo en §11: el enlace lleva al disco, no a algo que respalde el estilo.
- **Decisión del equipo:** La webapp muestra «Mismo estilo (clasificación de Blue Journey)». Los contratos y §11 aclaran que el enlace lleva al disco y no respalda el estilo.
- **Aplicado en:** [contratos §1, fuentes](../../contratos/modelo-y-oyentes.md#fuentes-de-los-datos-del-catálogo-semilla) y [contratos §11](../../contratos/skills-y-mcp.md#11-skills-router-y-mcp-resources).

### D-37 · Los productores no cuentan como conexión: falta confirmarlo
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#7, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/7#issuecomment-7680946942) define el primer salto como «mismo músico (`album_musicos`)», y esa tabla incluye el rol «productor» sin excluirlo · `docs/contratos.md:551`: «La producción no cuenta» · [#32, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/32#issuecomment-7935640074) lo deja «Para que el equipo lo revise».
- **Qué afecta:** qué discos se conectan. Se decidió al construir y ningún ticket registra una respuesta.
- **Recomendación:** confirmarlo. Los contratos dan un buen motivo: Alfred Lion produjo 8 discos de Blue Note y repetiría lo que ya dice el sello.
- **Decisión del equipo:** Se confirma: compartir productor no cuenta como conexión. Quien además toca en el disco sí cuenta.

### D-38 · `max_recommendations`: 3 o 5 por defecto
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/contratos.md:196`: «`max_recommendations` se puede omitir y vale 5», igual que en `app/contracts/cowork.py:21` · `docs/contratos.md:588`: «(1–5, 3 por defecto)».
- **Qué afecta:** contratos §4 y §12, y §5 del informe si muestra el pedido. No rompe nada: la webapp siempre manda el valor.
- **Recomendación:** usar 3 en los dos lugares, que es lo que pide [#32](https://github.com/Nicolas725/blue-journey-utn/issues/32) en la historia 12, o aclarar en §4 que 5 es el valor de la API cuando el campo falta.
- **Decisión del equipo:** El código no cambia. La cantidad se elige en el selector de la webapp, de 1 a 5, y empieza en 3. Los contratos aclaran que el 5 es el valor de la API cuando el dato falta.
- **Aplicado en:** [contratos §4](../../contratos/cowork-y-llm.md#4-post-coworkintent).

### D-39 · Cómo se arma el informe y quién lo escribe
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:169`: «un archivo por sección con su responsable, armado con `build.py`», y `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:195` y `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:204` mantienen el reparto y la revisión por PR · [#8, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/8#issuecomment-7663467375): «un archivo por sección, revisión por PR» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58): «Un solo redactor, para que tenga una única voz».
- **Qué afecta:** la hoja de ruta, el mapa ([#2](https://github.com/Nicolas725/blue-journey-utn/issues/2)) y [#8](https://github.com/Nicolas725/blue-journey-utn/issues/8).
- **Recomendación:** hay una decisión escrita en [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) y [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61): un solo `.md`, sin `build.py` ni plantilla. Al asentarla, incluir las líneas 195 y 204 de la hoja de ruta, que repiten el reparto fuera de la lista de tareas.
- **Decisión del equipo:** Vale [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58): un solo `.md`, un solo redactor y un revisor distinto. Se corrigen la hoja de ruta, incluidas las líneas 195 y 204, y el mapa.
- **Aplicado en:** [hoja de ruta, sección 6](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#6-qué-construimos-y-probamos), [sección 8](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#8-forma-de-implementación-workflow-agéntico) y [sección 9](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#9-orden-de-ejecución-y-cronograma), y [mapa](https://github.com/Nicolas725/blue-journey-utn/issues/2).

### D-40 · Sin anexos, parte de lo prometido queda sin lugar
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#8, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/8#issuecomment-7663467375): «Los anexos son extra», con un Anexo B de «`.env.example` y fragmento ampliado de `audit_trace.jsonl`» · [#20, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/20#issuecomment-7930664350): «Anexo C, de unas 2 carillas» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58): «Máximo 20 carillas en total, sin anexos».
- **Qué afecta:** §3, §8, §9 y §11. El Anexo A pasa a §3. Para el B y el C no está escrito qué se conserva.
- **Recomendación:** vale [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), que ya decidió no llevar anexos. Falta asentar los destinos: del B, las líneas de la cadena de proveedores en §8 y un fragmento de auditoría en §9; del C, la idea central, las 3 capas y las licencias en §11, y afuera el diagrama y el clasificador.
- **Decisión del equipo:** No hay anexos. La evolución de la Entrega 1 (Anexo A) va en §3, la cadena de proveedores en §8, un fragmento de auditoría en §9 y un párrafo sobre la caracterización a escala en §11. Lo demás queda afuera.
- **Aplicado en:** [hoja de ruta, sección 2](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#2-qué-debemos-entregar-formato-oficial), [sección 8](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#8-forma-de-implementación-workflow-agéntico) y [mapa](https://github.com/Nicolas725/blue-journey-utn/issues/2).

### D-41 · No hay ningún diagrama de la Entrega 2 en el repo
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/consignas_y_referencias/Entrega_final_SCEU.md:35`: «el diseño lógico completo (diagramas, contratos JSON/Pydantic» · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:21` enlaza el único diagrama, «Flujo del prototipo Blue Journey», a una página externa · [#63](https://github.com/Nicolas725/blue-journey-utn/issues/63): «Los diagramas tienen su fuente Mermaid y su imagen en el repo». Se buscaron Mermaid y archivos de diagrama versionados: solo aparece la Entrega 1.
- **Qué afecta:** §4 y §7 del informe y el Paquete Técnico.
- **Recomendación:** versionar la fuente de los diagramas de procesos y del flujo en dos vueltas, como ya pide [#63](https://github.com/Nicolas725/blue-journey-utn/issues/63). El externo no se pudo abrir: antes de reutilizarlo hay que compararlo con el código.
- **Decisión del equipo:** Se hacen dos diagramas a partir del código, el de procesos y el del flujo en dos vueltas, con su fuente Mermaid y su imagen en el repo, como pide [#63](https://github.com/Nicolas725/blue-journey-utn/issues/63). El externo no se usa.
- **Aplicado en:** [hoja de ruta, resumen](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#resumen-del-plan-1012) y [mapa](https://github.com/Nicolas725/blue-journey-utn/issues/2).

### D-42 · La caracterización a escala: en qué capa va cada fuente y qué límites tiene
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#21, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/21#issuecomment-7926523846) guarda los moods de AcousticBrainz por disco, en `album_moods`, y deja la «Capa 2 (MIR)» para grabaciones nuevas · [#22, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/22#issuecomment-7754073442) los pone en la capa de audio · [#22, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/22#issuecomment-7754073442): MusicBrainz «No hay moods oficiales, solo géneros», y es la otra fuente que elige [#21](https://github.com/Nicolas725/blue-journey-utn/issues/21) · [#20, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/20#issuecomment-7930664350): AcousticBrainz «cerró por la baja calidad de sus clasificadores de mood y género».
- **Qué afecta:** §11 del informe. Es una línea futura: no cambia nada construido.
- **Recomendación:** que valga [#21](https://github.com/Nicolas725/blue-journey-utn/issues/21), que es posterior y más específico: son valores por disco con fuente y licencia, así que van en SQL. Declarar juntas las dos limitaciones: una fuente casi no tiene el dato y la otra es de baja confianza. Depende de D-40.
- **Decisión del equipo:** La caracterización a escala se haría analizando el audio de discos digitalizados por el equipo, siempre que tengamos derecho a usarlos así. Los resultados se guardarían en tablas, por disco y con el método usado. Reemplaza a AcousticBrainz y MusicBrainz como fuentes de clima. §11 lo cuenta en un párrafo, como línea futura no construida.
- **Aplicado en:** [nota en la investigación](../../research/caracterizacion-musical-fuentes-y-herramientas.md) y [mapa](https://github.com/Nicolas725/blue-journey-utn/issues/2).

### D-43 · La investigación que respalda §11 no está en `dev`
- **Impacto:** Corrige
- **Qué dice cada fuente:** [#22, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/22#issuecomment-7754073442): «en la rama `research/caracterizacion-musical` (sin PR, no se mergea)» · [#20, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/20#issuecomment-7930664350) pide citar las fuentes «a partir de» esa investigación · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) rechaza «un enlace a un archivo que no existe en el commit que se entrega». `git ls-tree` confirma que el archivo no está en `dev` ni en `main`.
- **Qué afecta:** §11 y las citas de licencias.
- **Recomendación:** llevar el archivo a `docs/research/`, junto a las otras dos investigaciones, para que el enlace funcione con el tag. La alternativa es citar solo las fuentes primarias.
- **Decisión del equipo:** El archivo se lleva a `docs/research/` en `dev`.
- **Aplicado en:** [`docs/research/caracterizacion-musical-fuentes-y-herramientas.md`](../../research/caracterizacion-musical-fuentes-y-herramientas.md).

### D-44 · La hoja de ruta y el README describen un proyecto sin construir
- **Impacto:** Corrige
- **Qué dice cada fuente:** `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:151-172`: 15 tareas y ninguna marcada · [#32, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/32#issuecomment-7935640074): «La spec está implementada completa en `dev`» · `README.md:94`: «propuesta de división de tareas y decisiones abiertas» · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:189`: «Se descarta el reparto manual».
- **Qué afecta:** el README y la hoja de ruta, que forman parte del paquete. La hoja además nombra solo el alta (`docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:155`), scripts `prueba_1` a `prueba_4` (`docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:162-165`) y puntos por definir que ya están cerrados (`docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:139`).
- **Recomendación:** marcar lo hecho, dejar sin marcar lo que falta de verdad (capturas, informe y entrega), señalar §5 y §6 como históricas y corregir la línea del README.
- **Decisión del equipo:** Se marca lo hecho y se deja sin marcar lo que falta. Las secciones 5 y 6 de la hoja de ruta se señalan como históricas y se corrige la línea del README.
- **Aplicado en:** [hoja de ruta, sección 5](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#5-qué-nos-resta-por-definir-antes-de-repartir-la-implementación), [sección 6](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#6-qué-construimos-y-probamos) y [README](../../../README.md#estructura-de-referencia-en-esta-carpeta).

### D-45 · El README dice que alcanza con `.gitignore` para no entregar documentos
- **Impacto:** Corrige
- **Qué dice cada fuente:** `README.md:101`: «alcanza con agregarlos a `.gitignore` antes de empaquetar» · los dos directorios ya están versionados en el commit auditado (`docs/consignas_y_referencias/Entrega_final_SCEU.md:1` y `docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md:1`, entre otros), y `.gitignore` no actúa sobre archivos versionados.
- **Qué afecta:** el README y el armado del Paquete Técnico.
- **Recomendación:** si esos documentos se entregan, borrar la línea: es lo más simple, y otros archivos los enlazan. Si no, hay que sacarlos con `git rm --cached` y revisar esos enlaces. Igual siguen en el historial.
- **Decisión del equipo:** Los documentos se entregan con el repo y se borra esa línea del README.
- **Aplicado en:** [README](../../../README.md#seguridad-y-control-de-versiones).

## Texto viejo

### D-46 · La estructura del informe en su ticket original
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** [#8, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/8#issuecomment-7663467375) nombra «2 `SKILL.md`», «Critic» y el «diseño en papel de quitar de biblioteca» · [#12, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/12#issuecomment-7891804368): «Tres skills», y quitar «pasa a construirse» · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:7`: el Critic «se reemplaza por un validador determinístico».
- **Qué afecta:** solo confunde a quien tome [#8](https://github.com/Nicolas725/blue-journey-utn/issues/8) como fuente. [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) ya trae la estructura al día.
- **Recomendación:** que valga [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) y dejar en [#8](https://github.com/Nicolas725/blue-journey-utn/issues/8) un comentario que diga que la reemplaza.
- **Decisión del equipo:** Vale [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58). Se avisa con un comentario en [#8](https://github.com/Nicolas725/blue-journey-utn/issues/8).
- **Aplicado en:** [comentario en #8](https://github.com/Nicolas725/blue-journey-utn/issues/8#issuecomment-8040530987).

### D-47 · El video: descartado u opcional
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:56`: «no lo hacemos», y también `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:104` y `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:180` · [#2](https://github.com/Nicolas725/blue-journey-utn/issues/2): «Video demostrativo: solo obligatorio con datos confidenciales» · [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58), etapa 4: «Video corto opcional».
- **Qué afecta:** la hoja de ruta y el mapa. Ningún entregable: la consigna solo lo exige con información confidencial (`docs/consignas_y_referencias/Entrega_final_SCEU.md:37`).
- **Recomendación:** hay una decisión escrita en [#58](https://github.com/Nicolas725/blue-journey-utn/issues/58) y [#61](https://github.com/Nicolas725/blue-journey-utn/issues/61): es opcional. Falta asentarla en los tres lugares de la hoja de ruta y en el mapa.
- **Decisión del equipo:** El video es opcional. Se corrigen la hoja de ruta y el mapa.
- **Aplicado en:** [hoja de ruta, sección 2](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#2-qué-debemos-entregar-formato-oficial), [sección 4](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#4-decisiones-tomadas-1012), [sección 7](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#7-fuera-de-alcance-de-la-entrega-2) y [mapa](https://github.com/Nicolas725/blue-journey-utn/issues/2).

### D-48 · Consultas al docente sin respuesta registrada
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:94`: «Lo confirmamos con el docente en la clase 9» (el `503` también para las Recomendaciones) · [#8, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/8#issuecomment-7663467375): «En la clase 9 preguntamos al docente si los anexos cuentan» · [#2, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/2#issuecomment-7969827725): «se mantiene la lectura estricta». No hay registro de qué contestó.
- **Qué afecta:** la hoja de ruta y la forma de redactar §4.
- **Recomendación:** mantener la lectura estricta, que cumple la consigna sin confirmación (`docs/consignas_y_referencias/Entrega_final_SCEU.md:28`), y quitar la consulta pendiente. No escribir en el informe que el docente lo validó, salvo que alguien del equipo tenga esa respuesta. La de los anexos ya no hace falta.
- **Decisión del equipo:** Se mantiene la lectura estricta: con el MCP apagado, tampoco hay Recomendaciones. Se quita la consulta pendiente de la hoja de ruta, y el informe no dice que el docente lo validó.
- **Aplicado en:** [hoja de ruta, sección 4](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#4-decisiones-tomadas-1012) y [mapa](https://github.com/Nicolas725/blue-journey-utn/issues/2).

### D-49 · Los tickets enlazan versiones viejas de los documentos
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** [#34](https://github.com/Nicolas725/blue-journey-utn/issues/34) y los demás tickets de construcción enlazan los contratos en `main`, que no tienen `unknown_proposal`; los de `dev` sí (`docs/contratos.md:599`) · [#11, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/11#issuecomment-7890356236) enlaza la rama `docs/contratos-pydantic`, donde los contratos terminan en §10 y no nombran `remove_from_library`; los de `dev` sí (`docs/contratos.md:508`).
- **Qué afecta:** a quien llegue desde un ticket. Los enlaces abren: no están rotos.
- **Recomendación:** no editar los tickets. Llevar `dev` a `main` (D-04) arregla la mayoría. Para el resto, dejar un comentario en [#11](https://github.com/Nicolas725/blue-journey-utn/issues/11) y no borrar esa rama.
- **Decisión del equipo:** Los enlaces a `main` de los tickets ya se cambiaron a `dev`, así que no vale la recomendación de no editarlos. Para [#11](https://github.com/Nicolas725/blue-journey-utn/issues/11), un comentario enlaza los contratos vigentes. La rama `docs/contratos-pydantic` no se borra.
- **Aplicado en:** [comentario en #11](https://github.com/Nicolas725/blue-journey-utn/issues/11#issuecomment-8040531516).

### D-50 · Las investigaciones conservan recomendaciones que no se siguieron
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** `docs/research/fastmcp-python-resources-tools-pausa.md:237`: cancelar «sin llamar a ninguna Tool» · `docs/adr/0002-mcp-proceso-aparte-unico-escritor.md:15`: «Cancelar una Propuesta también pasa por una Tool» · `docs/research/proveedores-llm-openai-compatibles.md:99`: «LLM_TIMEOUT_SECONDS=25», contra los 20 s de `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:19`.
- **Qué afecta:** puede confundir a quien redacte. La primera, además, avisa que se actualizaron sus nombres y parece vigente.
- **Recomendación:** no reescribirlas. Agregar arriba que son una foto del 10/12/2026 y que lo vigente está en los ADR y los contratos.
- **Decisión del equipo:** No se reescriben. Se agrega arriba de las dos una nota: son del 10/12/2026 y lo vigente está en los ADR y los contratos.
- **Aplicado en:** [FastMCP en Python](../../research/fastmcp-python-resources-tools-pausa.md) y [proveedores LLM](../../research/proveedores-llm-openai-compatibles.md).

### D-51 · Router: «dos» o «dos o más» coincidencias
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** `docs/contratos.md:305`: «si coincidieron dos» · `AGENT_BOOTSTRAP.md:40`: «No match or two matches answer `no_skill`» · `docs/adr/0003-agente-una-llamada-estructurada-router-por-reglas.md:5`: «o coinciden dos» · `docs/contratos.md:526`: «si coinciden dos o más».
- **Qué afecta:** solo la redacción.
- **Recomendación:** usar «dos o más» en los tres lugares: en la ficha de un álbum pueden coincidir las tres skills.
- **Decisión del equipo:** Se usa «dos o más» en los tres lugares.
- **Aplicado en:** [contratos §4](../../contratos/cowork-y-llm.md#response_type-no_skill), [bootstrap](../../../AGENT_BOOTSTRAP.md#skills) y [ADR 0003, actualización](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md#actualización-24122026).

### D-52 · Cómo se evita resolver dos veces una Propuesta
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** `docs/contratos.md:378`: «el `UPDATE … WHERE status = …` no cambió ninguna fila» · `app/mcp_server/proposals.py:140`: «SELECT * FROM proposals WHERE id = %s FOR UPDATE» · `docs/contratos.md:356` lo dice bien: «con la fila bloqueada».
- **Qué afecta:** contratos §6, y §7 si lo cita. El comportamiento es el prometido: de cuatro decisiones simultáneas gana una (`tests/test_add_to_library.py:649-665`).
- **Recomendación:** que valga el código y corregir el paréntesis de la línea 378.
- **Decisión del equipo:** Vale el código. Se corrige la frase de los contratos.
- **Aplicado en:** [contratos §6](../../contratos/aprobacion-y-patch.md#transiciones).

### D-53 · Se nombra pgvector y el prototipo no usa vectores
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** `AGENT_BOOTSTRAP.md:21`: «PostgreSQL 16 + pgvector», igual que `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:19` y la imagen de `docker-compose.yml:20` · `docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md:96`: «Se descartaron embeddings (no explican)». Se volvió a buscar en `app/` y `db/`: no hay extensión, columna ni consulta de vectores.
- **Qué afecta:** §4, si da a entender que hay búsqueda por similitud.
- **Recomendación:** decir que la imagen lo trae y que el prototipo no lo usa. El motivo ya está en [#7](https://github.com/Nicolas725/blue-journey-utn/issues/7): permite sumarlo después sin rehacer tablas.
- **Decisión del equipo:** Se dice que la imagen de PostgreSQL trae pgvector y que el prototipo no lo usa.
- **Aplicado en:** [bootstrap](../../../AGENT_BOOTSTRAP.md#system-components) y [hoja de ruta, resumen](HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md#resumen-del-plan-1012).

### D-54 · La opción nativa que el README iba a documentar
- **Impacto:** Texto viejo
- **Qué dice cada fuente:** [#9, comentario](https://github.com/Nicolas725/blue-journey-utn/issues/9#issuecomment-7675926501): «el README documenta `docker compose up` + `npm run dev`, y la opción nativa» · `README.md:25` y `docs/adr/0002-mcp-proceso-aparte-unico-escritor.md:5` describen un único camino, con los servicios en Compose.
- **Qué afecta:** nada construido: el prototipo se levanta como dice el README.
- **Recomendación:** que valga el README y dar por descartada la opción nativa. Un solo camino es más fácil de sostener y de probar.
- **Decisión del equipo:** Se descarta la opción nativa. Vale el camino único del README.

## Puntos de partida de la spec

Los 10 se confirmaron. Ninguno se descartó.

| # | Punto de partida | Entrada |
|:-:|---|---|
| 1 | Informe en PDF o DOCX contra Google Doc | D-02 |
| 2 | Incluir `AGENT_BOOTSTRAP.md` y 2 `SKILL.md`, o describirlos y enlazarlos | D-03 |
| 3 | La estructura del informe habla de 2 skills, del Critic y de «quitar» en papel | D-46. La spec ya trae la estructura al día |
| 4 | El ADR 0003 dice «dos skills» y nombra dos temperaturas | D-25 |
| 5 | Hoja de ruta sin marcar y README con «decisiones abiertas» | D-44 |
| 6 | Frases sobre cómo suena un disco en la Prueba 2 | D-07 |
| 7 | La Prueba 4 rota de un proveedor simulado a Groq | D-05 |
| 8 | El mapa descartaba el video y ahora es opcional | D-47 |
| 9 | `main` no tiene el prototipo y varios enlaces apuntan ahí | D-04 y D-49. Matiz: los enlaces abren, pero muestran versiones viejas |
| 10 | «0% de datos inventados» y «≥ 60%» menos de tokens, sin medición | D-08 y D-28 |

## Suites de tests

Corridas durante la auditoría sobre el commit auditado. No hubo fallos ni tests omitidos.

| Suite | Comando | Resultado | Duración |
|---|---|---|---|
| Backend | `docker compose run --rm --build tests` | 410 de 410 pasan | 3 min 51 s |
| Webapp | `npm test` en `frontend/` | 89 de 89 pasan, en 10 archivos | 18 s |

## Verificación

Cuatro auditores informaron 106 hallazgos. Un verificador que no participó volvió a abrir las citas en su fuente y repitió las búsquedas de lo que «no está en ningún lado».

| | Cantidad |
|---|:-:|
| Hallazgos que encabezan una entrada | 54 |
| Hallazgos unidos a otra entrada | 49 |
| Hallazgos descartados | 3 |
| **Total** | **106** |

**Descartados**

- **A2-32:** los tickets viejos usan nombres anteriores al pase a inglés. No contradice nada vigente: los contratos traen la equivalencia (`docs/contratos.md:26-44`) y el mapa ya avisa que el código pasó al inglés.
- **A2-36:** un ticket llama «opcional» a `run_all_proofs.py`, que después se construyó. Construir algo opcional no contradice la decisión, y los contratos ya describen cómo se usa (`docs/contratos.md:690`).
- **A2-37:** detalles de tickets cerrados (forma del candidato y carpetas) que cambiaron al construir. Los documentos vigentes ya coinciden con el código, como `docs/contratos.md:67`.

**Lo que cambió al verificar**

- **D-32:** un hallazgo decía que el ejemplo de 2 saltos de *Kind of Blue* no se da con los datos reales. El camino sí existe y tiene tests; lo que no pasa es que el disco llegue al modelo.
- **D-20:** se proponía sumar también `PROOF_LLM_PAUSE_SECONDS` a `.env.example`. No tendría efecto, porque el script no la lee de `.env`.
- **D-11:** se presentaba como un incumplimiento de los contratos. No lo es: el proveedor sí queda registrado cuando hay una rotación.
- **D-12:** faltaba decir que cortar ante `402` es una decisión escrita en dos issues.
- **D-25:** «la Tool elegida» no afirma que la elija el modelo. Quedó como una ambigüedad del ADR.
- **D-01:** el método de trabajo con la IA no contradice ninguna fuente. Es parte del informe que falta.
- **Impacto:** la falta de un segundo proveedor real se informó con dos impactos distintos. Quedó en Bloquea (D-05), porque la spec no da por terminada la entrega sin eso.

**Trazabilidad.** En negrita, el hallazgo que encabeza la entrada.

| Auditor 1 | Auditor 2 | Auditor 3 | Auditor 4 |
|---|---|---|---|
| **A1-01** → D-01 | A2-01 → D-02 | **A3-01** → D-05 | A4-01 → D-03 |
| **A1-02** → D-02 | A2-02 → D-03 | A3-02 → D-04 | A4-02 → D-02 |
| **A1-03** → D-03 | A2-03 → D-04 | **A3-03** → D-06 | **A4-03** → D-08 |
| **A1-04** → D-04 | A2-04 → D-05 | A3-04 → D-07 | **A4-04** → D-07 |
| A1-05 → D-05 | **A2-05** → D-39 | A3-05 → D-07 | **A4-05** → D-28 |
| **A1-06** → D-12 | A2-06 → D-40 | **A3-06** → D-11 | **A4-06** → D-27 |
| A1-07 → D-06 | **A2-07** → D-46 | A3-07 → D-34 | **A4-07** → D-29 |
| **A1-08** → D-10 | **A2-08** → D-19 | **A3-08** → D-35 | **A4-08** → D-40 |
| A1-09 → D-07 | A2-09 → D-47 | A3-09 → D-44 | A4-09 → D-19 |
| **A1-10** → D-09 | **A2-10** → D-24 | A3-10 → D-25 | **A4-10** → D-30 |
| A1-11 → D-15 | **A2-11** → D-25 | A3-11 → D-25 | A4-11 → D-31 |
| **A1-12** → D-16 | A2-12 → D-08 | A3-12 → D-26 | **A4-12** → D-15 |
| **A1-13** → D-41 | **A2-13** → D-14 | A3-13 → D-19 | A4-13 → D-43 |
| A1-14 → D-01 | A2-14 → D-25 | A3-14 → D-25 | A4-14 → D-13 |
| A1-15 → D-19 | **A2-15** → D-26 | A3-15 → D-25 | **A4-15** → D-36 |
| A1-16 → D-24 | A2-16 → D-27 | **A3-16** → D-52 | A4-16 → D-34 |
| **A1-17** → D-18 | **A2-17** → D-22 | A3-17 → D-16 | **A4-17** → D-31 |
| **A1-18** → D-20 | **A2-18** → D-23 | **A3-18** → D-53 | **A4-18** → D-32 |
| **A1-19** → D-47 | **A2-19** → D-33 |  | A4-19 → D-25 |
| **A1-20** → D-48 | **A2-20** → D-34 |  | A4-20 → D-24 |
| A1-21 → D-44 | **A2-21** → D-21 |  | **A4-21** → D-17 |
|  | **A2-22** → D-37 |  | A4-22 → D-46 |
|  | **A2-23** → D-38 |  | A4-23 → D-39 |
|  | A2-24 → D-07 |  | A4-24 → D-44 |
|  | **A2-25** → D-44 |  | A4-25 → D-47 |
|  | A2-26 → D-48 |  | A4-26 → D-48 |
|  | **A2-27** → D-43 |  | A4-27 → D-49 |
|  | **A2-28** → D-49 |  |  |
|  | **A2-29** → D-42 |  |  |
|  | A2-30 → D-42 |  |  |
|  | A2-31 → D-16 |  |  |
|  | A2-32 → descartado |  |  |
|  | **A2-33** → D-50 |  |  |
|  | A2-34 → D-16 |  |  |
|  | **A2-35** → D-51 |  |  |
|  | A2-36 → descartado |  |  |
|  | A2-37 → descartado |  |  |
|  | **A2-38** → D-13 |  |  |
|  | **A2-39** → D-45 |  |  |
|  | **A2-40** → D-54 |  |  |

## Revisado sin discrepancias

**Comprobado por un auditor y por el verificador**

- **Botones ciegos:** no hay. La webapp solo escribe con `POST /cowork/intent` y `POST /cowork/approve` (`frontend/src/api.ts:135-146`), y las rutas `/api/*` son todas de lectura.
- **Único escritor:** `bj_api` solo tiene lectura sobre las tablas de dominio (`db/init/30-grants.sql:4`), con tests por rol.
- **Freno antes de cambiar datos:** alta y baja pasan por una Propuesta, `interrupt()` y una decisión. El límite está en D-06.
- **Pedido de la consigna:** la webapp manda los 4 campos (`frontend/src/ListenerWorkspace.tsx:114-119`).
- **Skills:** hay 3, con disparadores, reglas, Tools autorizadas y criterio de validación. Coinciden con los contratos en Tools y temperatura.
- **Hard Stops:** los cinco valores coinciden en ADR 0003, contratos y `.env.example`.
- **Evidencia y código:** los reportes son del código auditado. Nada cambió entre el commit que los generó (`c49fe4e`) y el auditado.
- **Auditoría exportada:** 45 eventos en orden, y cada vuelta conserva su `trace_id` de punta a punta.
- **Decisiones cerradas:** los 16 tickets del mapa y los 17 de construcción están cerrados.

**Comprobado solo por los auditores**

- **Claves:** no encontraron ninguna en los archivos versionados, en el historial de las ramas ni en los issues.
- **Contratos contra código:** campos, estados, transiciones, orden de los chequeos, códigos de error y pantallas, salvo lo anotado en las entradas.
- **Enlaces al repo:** todos los que hay en issues y documentos apuntan a un archivo que existe en su rama.
- **Entrega 1:** sus 6 figuras coinciden con el texto, y las cuentas de tokens suman bien.

## No se pudo comprobar

- **Que las 4 pruebas vuelvan a dar `APROBADA`.** La auditoría no las corre: se revisaron los scripts y la evidencia versionada.
- **Confirmar una Propuesta llamando directo al MCP (D-06).** Se dedujo del código. No se ejecutó, para no tocar los datos.
- **OpenRouter, Hugging Face y Ollama con el servicio real,** ni la velocidad de Ollama sin GPU.
- **Cuántas explicaciones tienen datos falsos.** No hay una muestra revisada.
- **Los tokens del peor caso.** Se estiman por cantidad de caracteres.
- **El diagrama externo que enlaza la hoja de ruta (D-41).** La página no se pudo leer.
- **Qué contestó el docente en la clase 9 (D-48).** No hay registro.
- **De dónde salen los resúmenes de los discos (D-35)** y si las relaciones dicen lo mismo que Wikipedia y Guitar Player. De MusicBrainz solo se consultaron los cuatro discos de D-34.
- **La vigencia de las licencias y los datos de *Kind of Blue*.** La spec los deja para la redacción.
- **La extensión del informe.** Todavía no hay qué medir, y las carillas de D-03 son una estimación.

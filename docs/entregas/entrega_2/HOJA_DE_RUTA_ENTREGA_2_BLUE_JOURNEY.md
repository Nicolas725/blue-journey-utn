# Blue Journey — Hoja de Ruta y Pendientes para la Entrega 2

> **Documento de alineación para el equipo:** Lucas Vallejos · Juan Manuel Alvares · Nicolás Collovati  
> **Fecha de elaboración:** 02/12/2026 · actualizado 09/12/2026 con `Resumen_Clase_8.md` · **replanteado 10/12/2026 tras la auditoría y las decisiones del equipo (sección 4)** · actualizado 12/12/2026 con la estructura del informe ([#8](https://github.com/Nicolas725/blue-journey-utn/issues/8)) · **actualizado 20/12/2026: la entrega se extendió al 26/12** · actualizado 21/12/2026: implementación agéntica con el workflow de skills ([Definir el reparto de la implementación y el cronograma](https://github.com/Nicolas725/blue-journey-utn/issues/15)) · **actualizado 24/12/2026 con las decisiones del [registro de discrepancias](DISCREPANCIAS.md)**: el prototipo está construido y falta lo que figura sin marcar en la sección 6  
> **Ventana oficial de entrega en campus SCEU:** Apertura **sábado 05/12/2026 (00:00)** · Cierre **sábado 26/12/2026 (23:59)** *(extendido el 20/12; el cierre original era el domingo 20/12/2026 23:59)* *(en Clase 8 se confirmó además una 9.ª clase de consultas antes del cierre)*  
> **Fuentes base revisadas:** [`Entrega_final_SCEU.md`](../../consignas_y_referencias/Entrega_final_SCEU.md), [`ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md`](../../consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md), [`GUIA_SOTA_2027_RAG_CAG_KAG_CACHE_CPU_Y_PROMPTS.md`](../../consignas_y_referencias/GUIA_SOTA_2027_RAG_CAG_KAG_CACHE_CPU_Y_PROMPTS.md), [`Resumen_Clase_8.md`](../../consignas_y_referencias/Resumen_Clase_8.md), material de Clases 5 a 8 y nuestra [`Entrega_1_N3_Blue_Journey_v2`](../entrega_1/Entrega_1_N3_Blue_Journey_v2.md).  
> **Vocabulario:** los términos del dominio (Oyente, Biblioteca personal, Catálogo semilla, Recomendación, Propuesta, Botón ciego) están definidos en [`GLOSSARY.md`](../../../GLOSSARY.md). Usarlos igual en el informe y en el código.

---

## Resumen del plan (10/12)

**Hasta el 12/12 cerramos todas las definiciones; del 13/12 al 20/12 construimos, probamos y redactamos.**

> **Actualización 20/12:** la entrega se extendió al **26/12/2026 23:59**. Al 20/12 quedaban definiciones abiertas (H–L), así que las fechas de las secciones 6 y 9 se rehacen en el punto **L**, con el nuevo cierre.
> **Actualización 21/12:** en [Definir el reparto de la implementación y el cronograma](https://github.com/Nicolas725/blue-journey-utn/issues/15) se resolvió llevar toda la implementación de forma agéntica usando el workflow de skills (`/to-spec` → `/to-tickets` → `/implement-spec`), sin reparto manual por persona ni cronograma día por día (ver secciones 8 y 9).

- **Prototipo mínimo funcional:** una única historia de usuario en **dos vueltas** que recorre las 4 pruebas. Vuelta 1: el Oyente tilda un álbum y pide Recomendaciones (solo lectura). Vuelta 2: tilda algunas y pide agregarlas a su Biblioteca personal (Propuesta con diff → aprobación → escritura → JSON Patch).
- **Stack:** backend **Python (FastAPI + FastMCP + Pydantic)**, frontend **React + TypeScript (Vite)**, **PostgreSQL 16** levantado con `docker compose up`. La imagen trae pgvector, pero el prototipo no lo usa.
- **Pruebas reproducibles:** un **script por prueba** que prepara el escenario, lo ejecuta contra las mismas puertas que usa la webapp y guarda la evidencia.
- **Diagramas:** el de procesos y el del flujo en dos vueltas se hacen a partir del código, con su fuente Mermaid y su imagen en el repo ([#63](https://github.com/Nicolas725/blue-journey-utn/issues/63)). El diagrama externo que se enlazaba acá no se usa.

---

## 1. Qué cambió y qué exige la Entrega 2

En la Clase 7 (25/11), el docente había comentado la posibilidad de entregar únicamente una definición arquitectónica orientada a *fine-tuning*/SLMs. Sin embargo, el **02/12/2026** se publicó en el campus la consigna oficial definitiva bajo el título:

> **Entrega 2 — Co-Work Real ("Zero Blind Buttons")**  
> Evolucionar el proyecto diseñado en la Entrega 1 integrando a la IA como **centro real de razonamiento y control del software**, eliminando el anti-patrón de *"app CRUD con botones ciegos + chatbot decorativo"*.

La consigna establece que el núcleo de la evaluación es definir con rigor el **diseño lógico de la arquitectura Co-Work Real y el método de trabajo con la IA**, incorporando además **el código del programa o prototipo funcional que el equipo logre plasmar**.

### Criterios de aprobación ("Filtro Gandalf")
Se aprueba con un **mínimo de 70/100 puntos**, siendo **eliminatorio aprobar las Pruebas 1 y 3**:

| Prueba | Puntaje | Carácter | Qué exige demostrar |
| :--- | :---: | :---: | :--- |
| **1. Cero Botones Ciegos — Apagado del Agente/MCP** | **30 pts** | **Eliminatoria** | Ningún botón ni endpoint muta datos ni dispara scripts a espaldas del agente. Toda acción pasa por `/cowork/intent` -> Agente -> FastMCP. Si `MCP_ENABLED=false` o se detiene FastMCP, toda mutación queda bloqueada (ej. `HTTP 503`) y la BD intacta. La consigna dice textualmente *"ninguna mutación, guardado **o generación central** del sistema puede completarse por detrás"* ([`Entrega_final_SCEU.md`](../../consignas_y_referencias/Entrega_final_SCEU.md), Prueba 1). |
| **2. Selección Contextual + Carga de Skill** | **25 pts** | Obligatoria | La UI emite `{selected_ids, current_view, human_intent, constraints}` sin copiar/pegar en un chat ni usar un *system prompt* monolítico. Un router liviano (reglas o SLM rápido) carga bajo demanda la `SKILL.md` exacta (mínimo 2 Skills modulares) y consulta **MCP Resources** filtrados por `selected_ids`. |
| **3. Freno HITL con Diff Exacto antes de Mutar** | **25 pts** | **Eliminatoria** | Toda operación sensible se divide en 2 fases atómicas con Pydantic: **Fase 1 (`interrupt()`):** calcula el Diff exacto (`valor_actual` vs. `valor_propuesto`), crea un `proposal_id` en `AWAITING_HUMAN_APPROVAL` sin tocar la BD y muestra una tarjeta UI. **Fase 2:** solo tras aprobación explícita (`approved=true` en `/cowork/approve`) ejecuta la MCP Tool y responde con **JSON Patch** (si `approved=false`, devuelve `CANCELLED_BY_HUMAN`). |
| **4. Trazabilidad Completa + Multi-Proveedor** | **20 pts** | Obligatoria | Registro verificable punta a punta (`audit_trace.jsonl` o tabla SQL): `Selección Humana -> Skill cargada -> MCP Tool -> Aprobación HITL (reviewed_by) -> JSON Patch`. Motor unificado con SDK compatible OpenAI configurable por `.env` (`Ollama`, `Groq`, `OpenRouter`, `Hugging Face`) con `FALLBACK_CHAIN` y **cero credenciales expuestas**. |

> **Nota:** la consigna oficial nombra explícitamente **`FastMCP`**, **Pydantic** e **`interrupt()`**. Por eso priorizamos un backend en Python (ver sección 4).

---

## 2. Qué debemos entregar (Formato oficial)

1. **Informe Técnico Obligatorio (15 a 20 carillas, en PDF o DOCX):** se maqueta en Google Docs y se entrega exportado a PDF. Las carillas se cuentan en ese PDF, y no lleva anexos.
   - Ficha Técnica de Entrega 2.
   - Diseño lógico completo: diagramas actualizados, contratos JSON/Pydantic, `AGENT_BOOTSTRAP.md`, mínimo 2 `SKILL.md`, flujo HITL en 2 fases, estrategia de trabajo con la IA asistente (Co-Work).
   - Evidencia documentada de las 4 pruebas (`PRUEBA_1` a `PRUEBA_4`).
2. **Paquete Técnico / Programa (en `.zip` o enlace a GitHub / GitLab):** se entrega el enlace al repo, con el tag `entrega-2` sobre el commit de `dev` que se entrega. El repo sigue privado: se invita al docente cuando el equipo lo indique. No se exporta un `.zip`.
   - Todos los archivos lógicos (`SKILL.md`, `AGENT_BOOTSTRAP.md`, esquemas Pydantic, `.env.example`, logs de trazabilidad `audit_trace.jsonl`) + el código o prototipo funcional implementado (**sin credenciales reales** y con `.env` en `.gitignore`).
3. **Video Demostrativo:** **opcional.** Solo es obligatorio para equipos con información confidencial, y Blue Journey trabaja con datos públicos. Si se graba, no reemplaza evidencia.

> **Aclaraciones clave de Clase 8 (`Resumen_Clase_8.md`, clase del 02/12):**
> * **Subida individual en el campus:** aunque el trabajo es grupal, **cada integrante (Lucas, Juan Manuel y Nicolás) debe subir su entrega en el formulario de calificaciones** para poder cargar la nota.
> * **Alcance del código y agentes:** el informe `.docx`/`.pdf` es el núcleo obligatorio; el código complementa demostrando las 4 pruebas, y si hubiera múltiples agentes basta demostrar **uno funcional** con el resto bien especificado (nuestra arquitectura con 1 Agente Coordinador único calza directo).
> * **Cero datos confidenciales / credenciales:** nunca subir claves reales ni datos privados al campus o repo.

---

## 3. Diagnóstico de Blue Journey: qué ya tenemos vs. qué nos falta

> **Diagnóstico del 10/12, anterior a la construcción.** Parte de lo que diseñó la Entrega 1 no se construyó: el grafo visual de sesiones, el comparador de grabaciones, la Capa Analizado, la caché de contexto y la memoria episódica ([D-31](DISCREPANCIAS.md)). ReAct y el Critic se reemplazaron por una sola llamada estructurada y un validador en código, y los límites vigentes son 20 s por proveedor y 60 s por vuelta ([ADR 0003](../../adr/0003-agente-una-llamada-estructurada-router-por-reglas.md)).

### Lo que ya nos deja bien parados desde Entrega 1 v2
* Concebimos Blue Journey como **Webapp exploratoria** (fichas documentales, grafo de sesiones, comparador de grabaciones, biblioteca personal) evitando el anti-patrón de chatbot genérico.
* Definimos un **único Agente Coordinador ReAct**, un **Harness determinístico**, un **Critic (`T ≈ 0`)**, límites estrictos (**Hard Cap 30.000 tokens / 25 s**) y la separación estricta entre **Capa Documentado** y **Capa Analizado**.
* Ya diseñamos **7 Tools MCP tipadas**, incluida `staging_propose_write`, además del **HITL Gate** y el stack híbrido **PostgreSQL + `pgvector` (BM25 + vectorial) + GraphRAG + CAG + Ollama SLM local + LLM API con fallback**.

### Las 4 brechas que nos separan de aprobar Entrega 2
1. **Formalizar "Cero Botones Ciegos" y el apagado `MCP_ENABLED=false` (Prueba 1):** ninguna mutación ni generación central de la app puede ejecutarse por un endpoint directo desde la UI. Todo viaja vía `POST /cowork/intent` -> Agente -> FastMCP, y devuelve `HTTP 503` si el MCP está apagado.
2. **Pasar de "solo Tools MCP + CAG único" a "MCP Resources + Skills Progresivas (`SKILL.md`)" (Prueba 2):** definir los **MCP Resources** de lectura (`bluejourney://...`) y dividir las reglas en **archivos `SKILL.md` modulares** con frontmatter YAML cargados bajo demanda.
3. **Convertir `staging_propose_write` y el `HITL Gate` en un flujo atómico de 2 fases con Diff + JSON Patch (Prueba 3):** desdoblar cada mutación sensible en **Tool de Propuesta** (no escribe, calcula el diff y devuelve `proposal_id`) y **Tool de Confirmación** (escribe solo con `approved=true` y devuelve **JSON Patch**).
4. **Implementar trazabilidad E2E real, router multi-proveedor por `.env` y empaquetado seguro (Prueba 4 + Clases 5–8):** logger `audit_trace.jsonl` (o tabla SQL), cliente LLM unificado con `FALLBACK_CHAIN`, `AGENT_BOOTSTRAP.md` y auditoría anti-leak.

### Hallazgos de la auditoría del 10/12 (no estaban en la versión anterior)
* **"Generación central" (Prueba 1):** lo central de Blue Journey no es mutar datos sino **generar** Recomendaciones y respuestas. Por eso el apagado del MCP debe bloquear también esos pedidos, no solo las escrituras.
* **El pipeline de ingesta de la Entrega 1 era una escritura automática:** sus validadores publicaban en el catálogo sin pasar por el agente. No era un **Botón ciego**, porque no había un control de la interfaz. Se resuelve sacándolo del alcance (el catálogo se carga con un seed).
* **El "alta inmediata en biblioteca personal" de la Entrega 1 era un Botón ciego:** pasa a ser una Propuesta que el Oyente aprueba. Es el único Botón ciego que hubo que eliminar, y el ejemplo real de la Prueba 1.
* **La Entrega 1 apuntaba a 1.000 álbumes;** el prototipo usa un Catálogo semilla de ~20. El recorte se documenta en el informe.
* **`Credenciales/` no estaba en [`.gitignore`](../../../.gitignore):** agregado el 10/12.
* **El código de ejemplo del docente (`aparato_multicanal/app.py`)** sirve de referencia de estructura, pero **todavía tiene endpoints REST tradicionales (`/api/action/approve`, `/api/mode`)** y su MCP solo lee. No copiar ese patrón para mutaciones.

---

## 4. Decisiones tomadas (10/12)

| # | Tema | Decisión | Por qué |
| :---: | :--- | :--- | :--- |
| 1 | Objetivo inmediato | Cerrar **todas las definiciones al 12/12** y repartir la implementación. | Deja 13–17/12 para construir y probar. El informe se redacta en paralelo, sin fechas intermedias ([#8](https://github.com/Nicolas725/blue-journey-utn/issues/8)). *(Al 20/12 no se había cumplido; la entrega se extendió al 26/12.)* |
| 2 | Prototipo | **Mínimo funcional**: una historia de **dos vueltas** (pedir Recomendaciones → agregar a la Biblioteca personal con aprobación) que recorre las 4 pruebas. | Clase 8: alcanza con uno funcional y el resto especificado. Las dos vueltas cargan **dos skills distintas**, que es el mínimo de la Prueba 2. |
| 3 | MCP apagado | Con `MCP_ENABLED=false`, **todo** `POST /cowork/intent` responde **503**, incluidas las Recomendaciones. La webapp solo permite mirar fichas. | Lectura estricta de "generación central", que cumple la consigna. |
| 4 | Ingesta | **Fuera de alcance.** El Catálogo semilla se carga con un **script de instalación**, que se puede repetir, y no cambia mientras se usa la aplicación. Sin staging de ingesta. | Proyecto local, solo entorno dev. Cierra el hueco de la Prueba 1 sin construir el pipeline. |
| 5 | Recomendación | **Relaciones del catálogo + LLM que explica:** una consulta busca álbumes conectados al seleccionado (músicos, sesiones, sello, estilo) y el LLM elige y explica el porqué ("KAG liviano"). | Lo más simple de construir, da explicaciones reales y es coherente con el GraphRAG de la Entrega 1. Se descartaron embeddings (no explican) y "solo LLM" (prompt gordo). |
| 6 | Catálogo semilla | **~20 álbumes reales** curados a mano en un archivo (JSON/SQL) con datos de **MusicBrainz (CC0)**. Las relaciones entre discos citan Wikipedia y Guitar Player, y los resúmenes se redactaron a partir de Wikipedia: el CC0 vale solo para los datos de los álbumes ([contratos §1](../../contratos/modelo-y-oyentes.md#fuentes-de-los-datos-del-catálogo-semilla)). **Sin APIs externas en tiempo de ejecución.** | Nada se rompe en vivo durante la demo. |
| 7 | Escrituras | Ver tabla de abajo: **"agregar a biblioteca" y "quitar de biblioteca" se construyen** *("quitar" se sumó el 20/12, en [#12](https://github.com/Nicolas725/blue-journey-utn/issues/12))*; "corregir preferencias", "resolver discrepancias" y "publicar en catálogo" quedan fuera del alcance, sin diseño escrito ([D-15](DISCREPANCIAS.md)). | La Prueba 1 exige dar cuenta de todas las escrituras de la Entrega 1. |
| 8 | Backend | **Python: FastAPI + FastMCP + Pydantic.** | La consigna nombra FastMCP, Pydantic e `interrupt()`. Se evaluó NestJS + TypeScript (viable con FastMCP TS + Zod), pero priorizamos coincidir con la consigna. Ver [ADR 0001](../../adr/0001-backend-python-por-consigna.md). |
| 9 | Frontend | **React + TypeScript (Vite).** | La consigna no lo restringe; la tarjeta del diff y aplicar JSON Patch son cómodos en React. |
| 10 | Entorno | **`docker compose up`** con **PostgreSQL 16** (la imagen trae pgvector, que no se usa), el **servidor MCP** y el **backend FastAPI**; solo el frontend (Vite) corre nativo. *(Corregido el 13/12: antes el backend corría fuera de Docker. Ver [ADR 0002](../../adr/0002-mcp-proceso-aparte-unico-escritor.md).)* | Igual en las 3 máquinas y en la evaluación; evita el bloqueo de drivers de PostgreSQL en Windows. |
| 11 | LoRA / fine-tuning | **Solo en el informe**, como línea futura. Sin entrenamiento ni `Modelfile`. | No suma puntos en ninguna prueba. |
| 12 | Pruebas reproducibles | **Un script por prueba** (ej. `prueba_1`) que prepara el escenario, llama a `/cowork/intent` y `/cowork/approve` como si fuera el Oyente, verifica la BD y **guarda la evidencia** en `docs/pruebas/`. **No hay botones de configuración en la webapp**; como mucho, un indicador de solo lectura del escenario activo. | Botones que apagan el MCP o resetean la BD serían botones ciegos y harían fallar la Prueba 1. Los scripts además generan la evidencia del informe. |
| 13 | Video | **Opcional.** *(La decisión original era no hacerlo.)* | Solo obligatorio con datos confidenciales. |

### Escrituras de la Entrega 1 y su destino en la Entrega 2 (base de la tabla de la Prueba 1)

| Escritura en Entrega 1 | Cómo era | En Entrega 2 | Detalle en el informe |
| :--- | :--- | :--- | :--- |
| Alta en biblioteca personal | Inmediata, sin agente (**Botón ciego**) | `/cowork/intent` → Propuesta → aprobación → JSON Patch | **Construida**, con evidencia real |
| Quitar de biblioteca | Implícita en "biblioteca editable" | `/cowork/intent` → Propuesta → aprobación → JSON Patch | **Construida** (skill `remove_from_library`) |
| Corregir preferencias (inferida → declarada) | Corrección manual del Oyente | **Fuera del alcance** | Una frase; no se escribe su diseño |
| Resolver discrepancias entre fuentes | Proceso de rectificación de catálogo | **Fuera del alcance** | Una frase; no se escribe su diseño |
| Publicar en catálogo compartido | Pipeline de ingesta con validadores automáticos | **Fuera del alcance**: se elimina la escritura automática y el Catálogo semilla se carga con el script de instalación | Una frase |

---

## 5. Qué nos resta por definir (antes de repartir la implementación)

> **Sección histórica.** Los 12 puntos están resueltos. Lo vigente está en los [contratos](../../contratos.md), los [ADR](../../adr/) y, para el informe, la [spec](https://github.com/Nicolas725/blue-journey-utn/issues/58).

Cada punto se trabaja en una sesión aparte y en paralelo entre los tres. El orden respeta las dependencias: un punto solo arranca cuando los que lo bloquean están cerrados.

**Seguimiento:** cada punto es un ticket del mapa [Mapa: Entrega 2 — Co-Work Real (Zero Blind Buttons)](https://github.com/Nicolas725/blue-journey-utn/issues/2) en GitHub, con los bloqueos cargados. Quien toma un ticket se lo asigna. Las investigaciones de A y B quedan en [`docs/research/`](../../research/).

| Definición pendiente | Responsable | Depende de |
| :--- | :--- | :--- |
| **A.** Cómo se implementan en Python con FastMCP los Resources filtrados por id, las Tools tipadas y la pausa de aprobación (`interrupt()` de LangGraph o Propuesta guardada en la BD) | investigación asistida | — |
| **B.** Qué proveedores compatibles con OpenAI podemos usar gratis o barato (Groq, OpenRouter, Hugging Face, Ollama en CPU), con qué modelos que llamen tools y con qué límites | investigación asistida | — |
| **C.** Conseguir el material del docente: código de ejemplo `aparato_multicanal`, su `AGENT_BOOTSTRAP.md` y el documento "GUIAS – SOLUCIONES – CHISMES" del campus | Lucas | — |
| **D.** Modelo de datos y armado del Catálogo semilla: tablas, relaciones que permiten recomendar, qué ~20 álbumes y alrededor de qué músicos | Nicolás | — |
| **E.** Estructura del informe técnico: índice de 15–20 carillas, herramienta de redacción y responsable por sección | Lucas | — |
| **F.** Arquitectura de procesos: backend FastAPI, servidor MCP aparte o embebido, dónde vive el agente, cómo se implementa la pausa y cómo se apaga el MCP | Juan Manuel | A |
| **G.** Modelos y controles del agente: proveedor principal y `FALLBACK_CHAIN`, router por reglas o con SLM, y si entran Critic, Hard Stops y abstención | Juan Manuel + Lucas | B |
| **H.** Contratos Pydantic y evento de auditoría: pedido, Propuesta y diff, aprobación, JSON Patch, línea de `audit_trace`. *Resuelto en [contratos](../../contratos.md).* | Juan Manuel | D, F |
| **I.** Las 2 `SKILL.md` y el `AGENT_BOOTSTRAP.md`: frontmatter, disparadores, tools y resources permitidos, criterio de validación, y si se suma una tercera skill | Lucas | C, F |
| **J.** Cómo se ve la webapp: vistas, selección múltiple, lista de Recomendaciones y tarjeta del diff. *Resuelto en [contratos §12](../../contratos/webapp-y-pruebas.md#12-webapp-qué-pedido-emite-cada-control).* | Lucas | H |
| **K.** Escenarios de prueba: qué hace cada script, cómo se apaga el MCP, cómo se simula el `429` y formato de la evidencia. *Resuelto en [contratos §13](../../contratos/webapp-y-pruebas.md#13-escenarios-de-prueba-y-evidencia).* | Juan Manuel + Nicolás | F, G |
| **L.** Reparto de la implementación y cronograma. *Resuelto en [Definir el reparto de la implementación y el cronograma](https://github.com/Nicolas725/blue-journey-utn/issues/15): implementación agéntica con el workflow de skills, sin reparto manual ni cronograma.* | los tres | D, E, H, I, J, K |

**Arrancan ya:** A, B, C, D y E.

**Todavía sin precisar** (se definirán cuando avancen los puntos anteriores):
* ~~Qué tan profunda es la explicación de cada Recomendación~~: resuelto en I ([`skills/recommend_albums/SKILL.md`](../../../skills/recommend_albums/SKILL.md)).

---

## 6. Qué construimos y probamos

> **Sección histórica.** Es la lista de tareas original, con lo hecho marcado. Lo que sigue sin marcar es lo que falta. Los nombres definitivos de los scripts (`proof_1` a `proof_4`) y lo que verifica cada uno están en los [contratos §13](../../contratos/webapp-y-pruebas.md#13-escenarios-de-prueba-y-evidencia).

El detalle fino sale de las definiciones de la sección 5 (especialmente [`docs/contratos.md`](../../contratos.md) y [`AGENT_BOOTSTRAP.md`](../../../AGENT_BOOTSTRAP.md)). El orden de ejecución surge del grafo de dependencias generado con `/to-tickets`, sin fechas intermedias ni asignaciones manuales (secciones 8 y 9).

### Construcción
- [x] **Base de datos y seed (`db/`):** `docker-compose.yml` con PostgreSQL 16, esquema SQL (catálogo, relaciones, Biblioteca personal, Propuestas, auditoría) y script de seed con el Catálogo semilla.
- [x] **Cliente LLM multi-proveedor:** SDK compatible OpenAI configurado por `.env`, con `FALLBACK_CHAIN` que rota ante `429` o timeout.
- [x] **Servidor FastMCP:**
  - **MCP Resources** de solo lectura (catálogo y relaciones del álbum, Biblioteca personal), filtrados por `selected_ids`.
  - **MCP Tools** tipadas con Pydantic: lecturas para recomendar, y los pares **proponer / confirmar** para agregar y para quitar de la Biblioteca personal.
  - Chequeo de `MCP_ENABLED` que rechaza todo con `HTTP 503`.
- [x] **Backend Co-Work (FastAPI):** `GET /api/library` (solo lectura; el estado compartido es la selección de cada pedido más la Biblioteca personal), `POST /cowork/intent`, `POST /cowork/approve`; router que carga **una sola** `SKILL.md` por pedido; registro de cada paso en `audit_trace.jsonl` y/o tabla SQL.
- [x] **Artefactos agénticos:** las 3 `SKILL.md`, `AGENT_BOOTSTRAP.md` y `.env.example` limpio (`.gitignore` ya excluye `Credenciales/`).
- [x] **Webapp (React + TypeScript):** vistas mínimas (catálogo/fichas, Recomendaciones, Biblioteca personal), selección múltiple que arma `{selected_ids, current_view, human_intent, constraints}`, barra de intención y tarjeta **`HITL_DIFF_CARD`** con `[Aprobar]` / `[Cancelar]` que aplica el **JSON Patch** devuelto.

### Pruebas y evidencia
- [x] **`prueba_1`:** MCP apagado → pedido de Recomendación y de alta → `503` en ambos y BD intacta. Genera `PRUEBA_1_ZERO_BLIND_BUTTONS.md` con la tabla de escrituras de la sección 4.
- [x] **`prueba_2`:** dos pedidos (Recomendación y alta) → evidencia del payload con `selected_ids` y de la skill distinta cargada en cada vuelta. Genera `PRUEBA_2_SELECCION_Y_SKILL.md`.
- [x] **`prueba_3`:** caso **aprobado** (pausa `AWAITING_HUMAN_APPROVAL`, BD intacta en el medio, diff exacto, `COMMITTED` + JSON Patch) y caso **cancelado** (`CANCELLED_BY_HUMAN`, BD intacta). Genera `PRUEBA_3_FRENO_HITL_DIFF.md`.
- [x] **`prueba_4`:** fragmento real de `audit_trace.jsonl` de punta a punta + failover de `FALLBACK_CHAIN` ante error simulado + verificación anti-leak. Genera `PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md`.
- [x] Regenerar la evidencia de las 4 pruebas en una sola corrida sobre el código final ([#62](https://github.com/Nicolas725/blue-journey-utn/issues/62)).
- [x] 4 capturas de la webapp real para el informe, en `docs/entregas/entrega_2/img/` ([#62](https://github.com/Nicolas725/blue-journey-utn/issues/62)).

### Informe y entrega
- [x] Redactar el **Informe Técnico (15–20 carillas, sin anexos)** según la estructura de la [spec](https://github.com/Nicolas725/blue-journey-utn/issues/58): un solo archivo, `docs/entregas/entrega_2/INFORME_ENTREGA_2.md`, con un solo redactor y un revisor distinto ([#63](https://github.com/Nicolas725/blue-journey-utn/issues/63)). Lo redactó un agente y lo revisó otro.
- [ ] Pasar el informe a un Google Doc, sumar las capturas y los diagramas, y exportarlo a PDF.
- [ ] Auditoría final del Filtro Gandalf: ningún Botón ciego, ninguna escritura sin aprobación, ningún prompt monolítico, ninguna clave expuesta.
- [ ] Entrega: **PDF del informe** + **enlace al repositorio**, con el tag `entrega-2` sobre `dev`. **Cada integrante sube la entrega en el campus.**

---

## 7. Fuera de alcance de la Entrega 2

* Pipeline de ingesta y llamadas a APIs externas (MusicBrainz, Discogs, Deezer) mientras corre la app.
* Entrenar un modelo con LoRA / fine-tuning (queda como línea futura en el informe).
* "Corregir preferencias", "resolver discrepancias" y "publicar en catálogo": no se construyen ni se escribe su diseño. "Quitar de biblioteca" se construye desde el 20/12.
* La UI en inglés: en la Entrega 2 todo lo que lee el Oyente va en español rioplatense.
* Botones de configuración de pruebas dentro de la webapp.

---

## 8. Forma de implementación (workflow agéntico)

Se descarta el reparto manual por capas o bloques entre integrantes ([Definir el reparto de la implementación y el cronograma](https://github.com/Nicolas725/blue-journey-utn/issues/15)). Toda la implementación del prototipo y de los scripts de prueba se ejecuta de manera agéntica siguiendo el workflow de skills de Matt Pocock:

1. **`/to-spec`:** sintetiza la especificación de implementación a partir de los contratos ([`docs/contratos.md`](../../contratos.md)), los ADRs ([`docs/adr/`](../../adr/)), el vocabulario del dominio ([`GLOSSARY.md`](../../../GLOSSARY.md)), [`AGENT_BOOTSTRAP.md`](../../../AGENT_BOOTSTRAP.md) y las 3 skills (`skills/*/SKILL.md`).
2. **`/to-tickets`:** descompone la especificación en *vertical slices* (*tracer bullets*) etiquetados `ready-for-agent` con dependencias nativas (`Blocked by`) en GitHub Issues.
3. **`/implement-spec`** (con `/implement`, `tdd` y `code-review`): despacha subagentes sobre la frontera de tickets desbloqueados en worktrees hacia una rama de integración, cerrando cada ticket a medida que se integra.

El **informe técnico** es un solo Markdown, con un solo redactor y un revisor distinto, sin reparto de secciones ni anexos. Su estructura es la de la [spec de la auditoría y el informe](https://github.com/Nicolas725/blue-journey-utn/issues/58), que reemplaza a [Definir la estructura del informe técnico](https://github.com/Nicolas725/blue-journey-utn/issues/8). La entrega final en el campus SCEU sigue siendo individual por cada integrante (Lucas, Juan Manuel y Nicolás).

---

## 9. Orden de ejecución y cronograma

No se fija un cronograma día por día ni hitos intermedios para la implementación ([Definir el reparto de la implementación y el cronograma](https://github.com/Nicolas725/blue-journey-utn/issues/15)):

- **Implementación y pruebas:** el orden de trabajo lo determina el grafo de dependencias (`Blocked by`) de los tickets generados por `/to-tickets` y ejecutados con `/implement-spec`.
- **Informe técnico:** sigue las etapas de la [spec](https://github.com/Nicolas725/blue-journey-utn/issues/58): evidencia nueva, redacción y revisión, y revisión del equipo. El formato final es un Google Doc exportado a PDF.
- **Entrega en campus SCEU:** cada integrante sube la entrega individualmente antes del cierre oficial vigente (ver [`README.md`](../../../README.md)).

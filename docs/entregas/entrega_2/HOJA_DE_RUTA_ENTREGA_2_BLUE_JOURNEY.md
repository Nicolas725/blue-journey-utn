# Blue Journey — Hoja de Ruta y Pendientes para la Entrega 2

> **Documento de alineación para el equipo:** Lucas Vallejos · Juan Manuel Alvares · Nicolás Collovati  
> **Fecha de elaboración:** 02/12/2026 (actualizado 09/12/2026 con `Resumen_Clase_8.md`)  
> **Ventana oficial de entrega en campus SCEU:** Apertura **sábado 05/12/2026 (00:00)** · Cierre **domingo 20/12/2026 (23:59)** *(en Clase 8 se confirmó además una 9.ª clase de consultas antes del cierre)*  
> **Fuentes base revisadas:** [`Entrega_final_SCEU.md`](../../consignas_y_referencias/Entrega_final_SCEU.md), [`ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md`](../../consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md), [`GUIA_SOTA_2027_RAG_CAG_KAG_CACHE_CPU_Y_PROMPTS.md`](../../consignas_y_referencias/GUIA_SOTA_2027_RAG_CAG_KAG_CACHE_CPU_Y_PROMPTS.md), [`Resumen_Clase_8.md`](../../consignas_y_referencias/Resumen_Clase_8.md), material de Clases 5 a 8 y nuestra [`Entrega_1_N3_Blue_Journey_v2`](../entrega_1/Entrega_1_N3_Blue_Journey_v2.md).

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
| **1. Cero Botones Ciegos — Apagado del Agente/MCP** | **30 pts** | **Eliminatoria** | Ningún botón ni endpoint muta datos ni dispara scripts a espaldas del agente. Toda acción pasa por `/cowork/intent` -> Agente -> FastMCP. Si `MCP_ENABLED=false` o se detiene FastMCP, toda mutación queda bloqueada (ej. `HTTP 503`) y la BD intacta. |
| **2. Selección Contextual + Carga de Skill** | **25 pts** | Obligatoria | La UI emite `{selected_ids, current_view, human_intent, constraints}` sin copiar/pegar en un chat ni usar un *system prompt* monolítico. Un router liviano (reglas o SLM rápido) carga bajo demanda la `SKILL.md` exacta (mínimo 2 Skills modulares) y consulta **MCP Resources** filtrados por `selected_ids`. |
| **3. Freno HITL con Diff Exacto antes de Mutar** | **25 pts** | **Eliminatoria** | Toda operación sensible se divide en 2 fases atómicas con Pydantic: **Fase 1 (`interrupt()`):** calcula el Diff exacto (`valor_actual` vs. `valor_propuesto`), crea un `proposal_id` en `AWAITING_HUMAN_APPROVAL` sin tocar la BD y muestra una tarjeta UI. **Fase 2:** solo tras aprobación explícita (`approved=true` en `/cowork/approve`) ejecuta la MCP Tool y responde con **JSON Patch** (si `approved=false`, devuelve `CANCELLED_BY_HUMAN`). |
| **4. Trazabilidad Completa + Multi-Proveedor** | **20 pts** | Obligatoria | Registro verificable punta a punta (`audit_trace.jsonl` o tabla SQL): `Selección Humana -> Skill cargada -> MCP Tool -> Aprobación HITL (reviewed_by) -> JSON Patch`. Motor unificado con SDK compatible OpenAI configurable por `.env` (`Ollama`, `Groq`, `OpenRouter`, `Hugging Face`) con `FALLBACK_CHAIN` y **cero credenciales expuestas**. |

---

## 2. Qué debemos entregar (Formato oficial)

1. **Informe Técnico Obligatorio (15 a 20 carillas, en PDF o DOCX):**
   - Ficha Técnica de Entrega 2.
   - Diseño lógico completo: diagramas actualizados, contratos JSON/Pydantic, `AGENT_BOOTSTRAP.md`, mínimo 2 `SKILL.md`, flujo HITL en 2 fases, estrategia de trabajo con la IA asistente (Co-Work).
   - Evidencia documentada de las 4 pruebas (`PRUEBA_1` a `PRUEBA_4`).
2. **Paquete Técnico / Programa (en `.zip` o enlace a GitHub / GitLab):**
   - Todos los archivos lógicos (`SKILL.md`, `AGENT_BOOTSTRAP.md`, esquemas Pydantic, `.env.example`, logs de trazabilidad `audit_trace.jsonl`) + el código o prototipo funcional implementado (**sin credenciales reales** y con `.env` en `.gitignore`).
3. **Video Demostrativo (MP4 o enlace, 3–5 min):**
   - Únicamente necesario si el equipo trabaja con información confidencial que no pueda exhibirse en vivo ni adjuntarse en el repositorio. *(Para Blue Journey usamos catálogo/datos públicos, por lo que no sería obligatorio salvo que decidamos grabarlo como extra).*

> **Aclaraciones clave de Clase 8 (`Resumen_Clase_8.md`, clase del 02/12):**
> * **Subida individual en el campus:** aunque el trabajo es grupal, **cada integrante (Lucas, Juan Manuel y Nicolás) debe subir su entrega en el formulario de calificaciones** para poder cargar la nota.
> * **Alcance del código y agentes:** el informe `.docx`/`.pdf` es el núcleo obligatorio; el código (`.zip`/GitHub/GitLab) complementa demostrando las 4 pruebas en el prototipo que logremos plasmar, y si hubiera múltiples agentes basta demostrar **uno funcional** con el resto bien especificado (nuestra arquitectura con 1 Agente Coordinador único calza directo).
> * **Cero datos confidenciales / credenciales:** nunca subir claves reales ni datos privados al campus o repo.

---

## 3. Diagnóstico de Blue Journey: qué ya tenemos vs. qué nos falta

### Lo que ya nos deja bien parados desde Entrega 1 v2
* Concepimos Blue Journey como **Webapp exploratoria** (fichas documentales, grafo de sesiones, comparador de grabaciones, biblioteca personal) evitando el anti-patrón de chatbot genérico.
* Definimos un **único Agente Coordinador ReAct**, un **Harness determinístico**, un **Critic (`T ≈ 0`)**, límites estrictos (**Hard Cap 30.000 tokens / 25 s**) y la separación estricta entre **Capa Documentado** y **Capa Analizado**.
* Ya diseñamos **7 Tools MCP tipadas**, incluida `staging_propose_write`, además del **HITL Gate** y el stack híbrido **PostgreSQL + `pgvector` (BM25 + vectorial) + GraphRAG + CAG + Ollama SLM local + LLM API con fallback**.

### Las 4 brechas que hoy nos separan de aprobar Entrega 2

1. **Formalizar "Cero Botones Ciegos" y el apagado `MCP_ENABLED=false` (Prueba 1):**
   * En Entrega 1 mencionamos que el alta en biblioteca personal era inmediata y que la compra/links quedaban fuera del LLM. En Entrega 2 hay que garantizar —y demostrar— que **ninguna mutación en la app** (editar biblioteca personal, corregir preferencias declaradas, promover un disco de `staging` a `Documentado` o resolver una discrepancia) se ejecuta por un endpoint CRUD directo desde la UI. Todo debe viajar vía `POST /cowork/intent` -> FastMCP, y devolver `HTTP 503` si `MCP_ENABLED=false`.
2. **Pasar de "solo Tools MCP + CAG único" a "MCP Resources + Skills Progresivas (`SKILL.md`)" (Prueba 2):**
   * Todavía no tenemos definidos los **MCP Resources** de lectura (`bluejourney://...`) ni divididas las reglas en **archivos `SKILL.md` modulares** con frontmatter YAML (`triggers`, `allowed_mcp_tools`, `allowed_mcp_resources`, `requires_hitl`) cargados bajo demanda a partir del payload `{selected_ids, current_view, human_intent, constraints}`.
3. **Convertir `staging_propose_write` y el `HITL Gate` en un flujo atómico de 2 fases con Diff + JSON Patch (Prueba 3):**
   * Hoy está conceptualizado como compuerta, pero falta desdoblar cada mutación sensible en **Tool de Propuesta** (solo lee, calcula diff `valor_actual` vs. `valor_propuesto` y devuelve `proposal_id` + tarjeta HITL sin tocar la BD) y **Tool de Confirmación** (solo escribe si `approved=true` y devuelve un **JSON Patch** para actualizar el delta en pantalla).
4. **Implementar trazabilidad E2E real, Router Multi-Proveedor por `.env` y empaquetado seguro (Prueba 4 + Clases 5–8):**
   * Falta el logger inmutable `audit_trace.jsonl` (o tabla SQL), un `llm_router.py` unificado (SDK compatible OpenAI para Ollama/Groq/OpenRouter/Hugging Face + `FALLBACK_CHAIN`), `AGENT_BOOTSTRAP.md`, el encapsulado `<untrusted_document>` para datos externos de MusicBrainz/Discogs (Clase 6), el alineamiento explícito del Critic + búsqueda híbrida al patrón **Jev + RAG** (`GUIA_SOTA_2027`) y asegurar que nuestra carpeta local `Credenciales/openrouter.json` nunca entre en el repo/.zip.

> **Nota técnica importante sobre el código de ejemplo del profe (`ENTREGABLE_CLASES_7_Y_8...`):**  
> El código demo de *Aparato Multicanal HITL* (`aparato_multicanal/app.py`) sirve como referencia de estructura Flask + PostgreSQL/`pgvector` + `AGENT_BOOTSTRAP.md`, pero **todavía tiene endpoints REST tradicionales (`/api/action/approve`, `/api/mode`)** y su MCP solo lee. En Blue Journey no debemos copiar ese patrón REST directo para mutaciones, sino implementar el flujo estricto `/cowork/intent` -> FastMCP -> Diff HITL -> `/cowork/approve` -> JSON Patch.

---

## 4. Qué nos resta por hacer (Checklist detallado)

### Fase 1 — Definiciones del equipo (Alinear antes de codear)
- [ ] **Definir el alcance exacto del prototipo funcional:** acotar la demo a un **catálogo semilla real y curado** (ej. 15–20 álbumes emblemáticos de jazz y blues con músicos, sesiones, discrepancias entre ediciones y algunos registros de `Analizado` / WJazzD) para probar todo punta a punta sin intentar ingestar 1.000 álbumes.
- [ ] **Elegir las 2 o 3 mutaciones sensibles protagonistas para las Pruebas 1 y 3:** en Blue Journey la consulta es mayormente de lectura, así que conviene elegir operaciones donde el Freno HITL + Diff tenga sentido musical real:
  1. **Biblioteca personal y perfil:** agregar/etiquetar discos o corregir una preferencia (`inferida` -> `declarada`).
  2. **Curación de catálogo (`staging` -> `Documentado`):** aprobar el alta o actualización de un álbum/sesión desde staging.
  3. **Resolución de discrepancias documentales:** registrar o resolver un conflicto entre fuentes (ej. créditos o año de reedición) conservando versión y fuente.
- [ ] **Definir el entorno de ejecución del prototipo:** confirmar si corremos la demo con **PostgreSQL 16 + `pgvector` local** (como exige nuestra arquitectura de Entrega 1 y la cátedra) o si además dejamos un script de inicialización reproducible (`setup_db.py` / `docker-compose.yml`).
- [ ] **Definir el rol de LoRA / Fine-Tuning (Clase 7) en Entrega 2:** decidir si queda documentado en el informe + un `Modelfile` / ejemplo de especialización SLM (ej. extractor JSON de fichas discográficas o clasificador de intenciones en Ollama), ya que el Filtro Gandalf **no exige** entrenar un modelo en Colab como criterio eliminatorio.

### Fase 2 — Diseño Lógico y Artefactos Agénticos Obligatorios
- [ ] Redactar `AGENT_BOOTSTRAP.md` para el repositorio de Blue Journey (qué capacidades otorga, consentimiento informado, prohibición de ejecución a ciegas, mapa de componentes).
- [ ] Definir el archivo `.env.example` limpio (con `MCP_ENABLED=true`, `LLM_PROVIDER`, `FALLBACK_CHAIN=ollama,groq,openrouter,huggingface`, DB URL y variables vacías de API keys) y configurar `.gitignore`.
- [ ] Definir formalmente los **contratos JSON / esquemas Pydantic** (`schemas.py`):
  - `IntentPayload` (`selected_ids`, `current_view`, `human_intent`, `constraints`)
  - `HITLProposal` y `FieldDiff` (`proposal_id`, `status=AWAITING_HUMAN_APPROVAL`, `diffs` con `valor_actual` / `valor_propuesto`)
  - `HITLApprovalRequest` (`proposal_id`, `approved`, `reviewed_by`, `comment`)
  - `JSONPatchOp` (`op`, `path`, `value`)
  - `AuditTraceEvent` (`ts`, `trace_id`, `stage`, `selected_ids`, `skill_loaded`, `mcp_tool`, `proposal_id`, `hitl_decision`, `reviewed_by`, `json_patch`, `provider_used`)
- [ ] Diseñar y escribir al menos **3 Skills progresivas** (`skills/<nombre>/SKILL.md` con frontmatter YAML y criterios de validación):
  - `skills/investigar_comparacion/SKILL.md` (lectura en `Documentado`, `Analizado` y comparación multi-salto con citas y abstención *Jev + RAG*).
  - `skills/explorar_descubrimiento/SKILL.md` (afinidad vs. exploración sobre GraphRAG + preferencias aisladas del oyente).
  - `skills/curar_y_gestionar_catalogo/SKILL.md` (toda mutación en biblioteca personal, staging o discrepancias con `requires_hitl: true` obligatorio).

### Fase 3 — Implementación del Prototipo Co-Work Real
- [ ] **Base de datos e ingesta semilla (`db/`):** crear esquema SQL en PostgreSQL 16 + `pgvector` (`documentado_obras`, `documentado_grabaciones`, `documentado_discrepancias`, `analizado_features`, `grafo_nodos`, `grafo_aristas`, `biblioteca_personal`, `staging_propuestas`, `audit_trace`) + script seed con ~15–20 discos reales de jazz/blues.
- [ ] **Motor Multi-Proveedor (`llm_router.py`):** cliente único con SDK compatible OpenAI que lea `.env`, use un SLM rápido/Ollama como router de intención/Skill y rote automáticamente según `FALLBACK_CHAIN` ante errores `HTTP 429` o timeout.
- [ ] **Servidor FastMCP (`mcp_server/blue_journey_mcp.py`):**
  - Exponer **MCP Resources** de solo lectura (`bluejourney://catalog/albums`, `bluejourney://catalog/discrepancies`, `bluejourney://profile/library`, `bluejourney://graph/sessions`).
  - Exponer **MCP Tools** tipadas con Pydantic: las de lectura (`sql_get_catalog_facts`, `graph_traverse_relations`, `rag_hybrid_search`, `analizado_get_features`, `profile_get_context`, `fetch_external_metadata` con sanitización `<untrusted_document>`) y las de mutación desdobladas en 2 fases (`proponer_edicion_biblioteca`, `confirmar_edicion_biblioteca`, `proponer_curacion_catalogo`, `confirmar_curacion_catalogo`, `proponer_resolucion_discrepancia`, `confirmar_resolucion_discrepancia`).
  - Implementar chequeo estricto de `MCP_ENABLED` (si es `false`, rechazar toda mutación con `HTTP 503`).
- [ ] **Harness y Orquestador Co-Work (`backend/app.py` o FastAPI):**
  - Endpoints principales: `GET /` (Webapp exploratoria), `GET /cowork/state` (estado de solo lectura), `POST /cowork/intent`, `POST /cowork/approve`.
  - Router de Skills bajo demanda (inyecta **solo** la `SKILL.md` elegida + datos filtrados por `selected_ids`).
  - Integración del **Critic (`T ≈ 0`)** + compuerta de abstención (*Jev + RAG*) + **Hard Stops** (máx. iteraciones/tool calls/30.000 tokens/25 s) + escritura de cada evento en `audit_trace.jsonl` y/o SQL.
- [ ] **Webapp Exploratoria sin Botones Ciegos (`frontend/`):**
  - Vistas interactivas mínimas: Catálogo & Fichas (`Documentado`/`Analizado`), Grafo de Sesiones / Comparador y Biblioteca Personal.
  - Selección contextual múltiple (`checkboxes` / nodos seleccionados -> arma `{selected_ids, current_view, human_intent, constraints}`).
  - Barra de intención humana + botones asistidos que disparan `/cowork/intent` (nunca SQL directo).
  - Tarjeta de **Generative UI HITL (`HITL_DIFF_CARD`)** mostrando `valor_actual` vs. `valor_propuesto` con botones `[Aprobar cambio]` / `[Cancelar]` conectados a `/cowork/approve`, aplicando el **JSON Patch** devuelto sobre la vista viva.

### Fase 4 — Ejecución de las 4 Pruebas y Auditoría Anti-Leak
- [ ] **Ejecutar y documentar Prueba 1 (`PRUEBA_1_ZERO_BLIND_BUTTONS.md`):** auditoría completa de endpoints/acciones eliminadas respecto a Entrega 1 + evidencia real (request/response + estado BD intacto) con `MCP_ENABLED=false` devolviendo `HTTP 503`.
- [ ] **Ejecutar y documentar Prueba 2 (`PRUEBA_2_SELECCION_Y_SKILL.md`):** evidencia del payload con `selected_ids` desde la Webapp, decisión del router cargando únicamente la `SKILL.md` correspondiente y consulta acotada al MCP Resource.
- [ ] **Ejecutar y documentar Prueba 3 (`PRUEBA_3_FRENO_HITL_DIFF.md`):** evidencia completa de un caso **aprobado** (pausa `AWAITING_HUMAN_APPROVAL`, BD intacta en el medio, diff exacto, `approved=true`, `COMMITTED` + JSON Patch) y un caso **rechazado** (`approved=false` -> `CANCELLED_BY_HUMAN`, BD intacta).
- [ ] **Ejecutar y documentar Prueba 4 (`PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md`):** fragmento real de `audit_trace.jsonl` / tabla SQL punta a punta + prueba de failover en `FALLBACK_CHAIN` ante error simulado (`429`/offline) + verificación de `.gitignore` / cero credenciales expuestas.

### Fase 5 — Informe Técnico (15–20 carillas) y Empaquetado Final
- [ ] Redactar el **Informe Técnico Obligatorio (15–20 carillas)** integrando: Ficha Técnica Entrega 2, evolución Entrega 1 -> Entrega 2 (Co-Work Real + Jev/RAG/CAG/KAG + Clases 5–8), diagramas actualizados, contratos Pydantic, `AGENT_BOOTSTRAP.md`, las `SKILL.md`, arquitectura Multi-IA y la evidencia completa de las 4 pruebas.
- [ ] Correr auditoría final ("Filtro Gandalf") verificando que no quede ningún botón ciego, ninguna mutación sin HITL, ningún prompt monolítico y ninguna clave expuesta (revisar especialmente no incluir la carpeta local `Credenciales/`).
- [ ] Preparar entrega final: **PDF/DOCX del informe (15–20 carillas)** + **`.zip` o repositorio GitHub/GitLab reproducible** (y evaluar si hace falta video o no).

---

## 5. Propuesta de división de trabajo (para validar entre los 3)

Tomando como base los roles definidos en nuestra **Entrega 1 v2** (*Lucas: Negocio · Nicolás: Datos · Juan Manuel: Arquitectura y Lógica*):

* **Lucas Gabriel Vallejos (Negocio, Flujos HITL, Skills de Dominio y Co-Work UI/Informe):**
  * Definir los casos de uso protagonistas de Blue Journey para las Pruebas 1 y 3 (biblioteca personal, curación de catálogo, discrepancias musicales) y sus reglas de rigor musical.
  * Redactar los criterios funcionales de las `SKILL.md` (disparadores, restricciones de dominio jazz/blues, cuándo exigir abstención o HITL).
  * Liderar la narrativa de negocio/Co-Work del Informe Técnico (15–20 carillas) y validar la experiencia exploratoria de la Webapp (cero chatbot genérico, tarjeta Diff clara para un oyente).
* **Nicolás Collovati (Datos, PostgreSQL/pgvector, MCP Resources, Trazabilidad y Evidencias):**
  * Armar el modelo físico PostgreSQL 16 + `pgvector` + catálogo semilla real (~15–20 álbumes, grafo de sesiones, `staging`, `biblioteca_personal` y tabla/log `audit_trace.jsonl`).
  * Implementar los **MCP Resources** y herramientas de lectura (`sql_get_catalog_facts`, `rag_hybrid_search` estilo *Jev + RAG*, `graph_traverse_relations`, `analizado_get_features`).
  * Configurar `.env.example`, `AGENT_BOOTSTRAP.md`, auditoría anti-leak y recolección de logs/evidencias reales de las 4 pruebas.
* **Juan Manuel Alvares (Arquitectura, Servidor FastMCP, Harness HITL, Multi-IA Router):**
  * Diseñar e implementar el puente `/cowork/intent` + `/cowork/approve`, el flag `MCP_ENABLED=false` (`HTTP 503`) y el orquestador/Harness con cargador dinámico de `SKILL.md`, Critic `T ≈ 0` y Hard Stops.
  * Implementar los esquemas Pydantic de 2 fases (`proponer_*` con `interrupt()` + diff exacto / `confirmar_*` con JSON Patch) y el `llm_router.py` multi-proveedor con `FALLBACK_CHAIN`.
  * Liderar la arquitectura técnica y diagramas actualizados en el Informe Técnico.

*(La UI liviana de la Webapp exploratoria y el testeo cruzado de las 4 pruebas conviene hacerlos integrados entre los tres en la semana previa al cierre).*

---

## 6. Decisiones concretas para resolver en la próxima charla del equipo

1. **¿Qué 2 o 3 acciones de Blue Journey vamos a implementar de verdad en la UI para demostrar las Pruebas 1 y 3?** *(Sugerencia: editar biblioteca/preferencias declaradas + resolver discrepancia o aprobar alta desde `staging`).*
2. **¿Usamos FastAPI + HTML/JS puro (o Flask + HTML/JS) para el prototipo?** *(Lo más liviano para conectar con FastMCP y generar JSON Patch sin armar un build complejo).*
3. **¿Corremos el prototipo sobre PostgreSQL 16 + `pgvector` local o armamos un `docker-compose.yml` para que corra idéntico en las máquinas de los tres y en la evaluación?**
4. **Cronograma tentativo (18 días hasta el 20/12):**
   * *03/12 – 06/12:* Alinear alcance, contratos Pydantic, esquema DB semilla y `SKILL.md`.
   * *07/12 – 13/12:* Implementar prototipo Co-Work (FastMCP + Harness HITL + Router Multi-IA + Webapp exploratoria).
   * *14/12 – 17/12:* Ejecutar las 4 pruebas del Filtro Gandalf, capturar evidencias reales y auditar seguridad/anti-leak.
   * *18/12 – 20/12:* Cerrar Informe Técnico (15–20 carillas), revisión cruzada y envío en SCEU antes del 20/12 23:59.

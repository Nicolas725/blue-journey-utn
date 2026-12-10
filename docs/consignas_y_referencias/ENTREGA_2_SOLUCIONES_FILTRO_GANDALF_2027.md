# ENTREGA 2 — SOLUCIONES MODELO DEL FILTRO GANDALF Y PROMPTS PARA TU IA

> Cátedra Ariel García Traba — Solucionario Operativo Filtro Gandalf (4 Pruebas + Prompts para IA Asistente)
>
> CURSO AGENTES IA 2027 (NIVEL 3) | ENTREGA 2 — SOLUCIONES Y PROMPTS CO-WORK

**NIVEL 3 — USUARIOS AGÉNTICOS (CICLO 2027)**

Explicación práctica de cada una de las 4 pruebas obligatorias, ejemplos reales en formato Markdown (.md) listos para adaptar al informe técnico (15–20 carillas) y prompts exactos para dirigir a tu IA asistente en modo Co-Work.

## 1. Prueba 1: Cero Botones Ciegos — Apagado del Agente/MCP (30 pts · Eliminatoria)

### Explicación

La Prueba 1 es el test de verdad arquitectónica de la Entrega 2. Su objetivo es demostrar que la Inteligencia Artificial ocupa realmente el centro de control del software y no es un panel de chat lateral pegado sobre una aplicación CRUD tradicional. En un software convencional, si el usuario presiona [Guardar], [Aprobar] o [Imprimir], el botón dispara un POST/PUT/DELETE directo a la base de datos o ejecuta un script local a espaldas del agente: si apagás la IA, todo sigue igual. Eso prueba que no hay Co-Work.

Bajo el principio Zero Blind Buttons, la interfaz de usuario (UI) pierde el permiso de escribir directamente sobre la base de datos o accionar dispositivos físicos. Su única responsabilidad es mostrar estado compartido (solo lectura), capturar qué seleccionó el humano junto con su intención breve y enviar ese payload al puente /cowork/intent. Toda mutación nace del razonamiento del agente y se ejecuta exclusivamente mediante herramientas tipadas del servidor FastMCP. Por eso, cuando se detiene el servidor MCP o se configura MCP_ENABLED=false, el sistema bloquea de raíz cualquier mutación devolviendo HTTP 503 Service Unavailable y dejando la base intacta. En la entrega, esto se demuestra lógica y/o operativamente: documentando la eliminación de endpoints ciegos de la Entrega 1 y, si hay prototipo funcional, adjuntando el log/captura del bloqueo 503 ante el apagado del agente.

**Ejemplo Modelo — PRUEBA_1_ZERO_BLIND_BUTTONS.md**

````markdown
# PRUEBA 1 — CERTIFICACIÓN ZERO BLIND BUTTONS

## Auditoría de Botones Migrados desde Entrega 1
| Acción UI | Entrega 1 (Botón Ciego ELIMINADO) | Entrega 2 (Co-Work ACTIVO) | Con MCP Apagado |
| :--- | :--- | :--- | :--- |
| Aprobar orden | POST /api/ordenes/aprobar (SQL directo) | POST /cowork/intent -> Skill ajustar_registro -> MCP | Bloqueado (HTTP 503) |
| Actualizar monto | PUT /api/ordenes/{id} | POST /cowork/intent -> Diff HITL -> MCP | Bloqueado (HTTP 503) |
| Imprimir ticket | script print_ticket.py desde botón | POST /cowork/intent -> Skill leer_dispositivo_mcp | Bloqueado (HTTP 503) |

## Evidencia de Apagado (MCP_ENABLED=false)
- Estado previo BD: ORD-101.prioridad = 'media'
- Envío UI -> POST /cowork/intent: {"selected_ids": ["ORD-101"], "human_intent": "subí prioridad a alta"}
- Respuesta obtenida: HTTP 503 {"detail": "Agente/MCP desactivado. Zero Blind Buttons impide mutar datos."}
- Estado posterior BD: ORD-101.prioridad = 'media' (0 filas modificadas). Veredicto: APROBADA.
````

**CÓMO PEDÍRSELO A TU IA PARA CO-WORK (COPIAR Y PEGAR)**

```text
"Auditá mi proyecto de Entrega 1 y listá todos los botones, endpoints REST o scripts que hoy escriben en la base de datos o accionan dispositivos sin pasar por el agente. Diseñá el plan para eliminar esos botones ciegos y redirigirlos al puente POST /cowork/intent. Además, agregá un flag MCP_ENABLED=false que bloquee toda mutación con HTTP 503 cuando el agente o FastMCP estén apagados, y redactá el archivo PRUEBA_1_ZERO_BLIND_BUTTONS.md con la tabla comparativa Entrega 1 vs. Entrega 2 y el protocolo de prueba."
```

## 2. Prueba 2: Selección Contextual + Carga Dinámica de Skill (25 pts)

### Explicación

Uno de los mayores problemas de los chatbots tradicionales es la fricción: obligan al humano a copiar datos de una tabla, pegarlos en una caja de texto y redactar explicaciones largas. Al mismo tiempo, los desarrolladores suelen cometer el error de concentrar todas las reglas del sistema en un único system prompt monolítico de miles de palabras, lo que dispara el gasto de tokens, aumenta la latencia y provoca alucinaciones en modelos locales o medianos.

La Prueba 2 resuelve ambos problemas mediante dos mecanismos combinados: Estado Compartido y Skills Progresivas (SKILL.md). Cuando el operador marca una o varias filas, nodos o registros en la pantalla y escribe una orden breve ('ajustá esto', 'auditá riesgos'), la interfaz envía automáticamente un payload estructurado {selected_ids, current_view, human_intent, constraints}. Un enrutador liviano (reglas deterministas o un SLM rápido como qwen2.5:3b / llama-3.1-8b-instant) inspecciona esa intención y carga bajo demanda únicamente el archivo SKILL.md correspondiente (con sus disparadores, precondiciones, reglas y MCP Tools autorizadas). Luego, el agente consulta el MCP Resource filtrando solo los selected_ids, garantizando contexto exacto con mínimo consumo de tokens.

**Ejemplo Modelo — PRUEBA_2_SELECCION_Y_SKILL.md**

````markdown
# PRUEBA 2 — SELECCIÓN CONTEXTUAL + CARGA DINÁMICA DE SKILL

## 1. Payload Emitido por la UI (Sin Copiar/Pegar)
{
  "selected_ids": ["ORD-101", "ORD-102"],
  "current_view": "tabla_ordenes",
  "human_intent": "subí prioridad a alta",
  "constraints": { "max_registros_lote": 5 }
}

## 2. Decisión del Router de Skills (Carga Bajo Demanda)
- Skill cargada: skills/ajustar_registro/SKILL.md (triggers: 'ajustá', 'prioridad', 'monto')
- Skills NO cargadas: auditar_y_proponer, leer_dispositivo_mcp (ahorro de ventana de contexto)

## 3. Lectura Focalizada desde MCP Resource (project://state/ordenes)
- ORD-101: cliente='Metalúrgica Sur', prioridad='media' -> candidata a cambio
- ORD-102: cliente='Clínica Oeste', prioridad='alta' -> sin cambios necesarios
- Veredicto: APROBADA (leyó selected_ids reales y cargó la SKILL.md exacta).
````

**CÓMO PEDÍRSELO A TU IA PARA CO-WORK (COPIAR Y PEGAR)**

```text
"Definí el contrato JSON de selección contextual ({selected_ids, current_view, human_intent, constraints}) para las pantallas principales de mi proyecto. Creá 3 archivos modulares en skills/<nombre>/SKILL.md (con frontmatter YAML: name, triggers, allowed_mcp_tools, allowed_mcp_resources y requires_hitl) evitando un system prompt monolítico. Implementá la función router que elige qué SKILL.md cargar bajo demanda y redactá PRUEBA_2_SELECCION_Y_SKILL.md con un caso real de mi dominio."
```

## 3. Prueba 3: Freno HITL con Diff Exacto antes de Mutar (25 pts · Eliminatoria)

### Explicación

Un agente con herramientas conectadas a bases de datos reales, mensajería o hardware físico nunca puede operar a ciegas en operaciones sensibles. Si la IA modifica un monto, borra un registro, envía un correo externo o dispara una impresora/actuador sin intervención humana, cualquier ambigüedad del lenguaje natural se convierte en un incidente en producción. Por eso la Prueba 3 es eliminatoria.

El patrón Human-in-the-Loop (HITL) divide obligatoriamente toda operación de impacto en dos fases atómicas. En la Fase 1 (Propuesta y Pausa / interrupt()), el agente invoca la MCP Tool de simulación o propuesta (ej. proponer_ajuste_registros), que NO escribe en la base de datos: calcula el Diff exacto (registro, campo, valor actual vs. valor propuesto), genera un proposal_id en estado AWAITING_HUMAN_APPROVAL y devuelve una tarjeta interactiva (Generative UI) a la pantalla del operador. En la Fase 2 (Aprobación Explícita), el humano inspecciona el Diff y envía approved=true (o false para cancelar). Solo con aprobación explícita el servidor MCP ejecuta la mutación y responde con un JSON Patch para actualizar únicamente el delta en la UI.

**Ejemplo Modelo — PRUEBA_3_FRENO_HITL_DIFF.md**

````markdown
# PRUEBA 3 — FRENO HITL CON DIFF EXACTO ANTES DE MUTAR

## Fase 1 — Pausa Obligatoria (interrupt())
{
  "ui_component": "HITL_DIFF_CARD",
  "proposal": {
    "proposal_id": "HITL-8F3A19C2",
    "status": "AWAITING_HUMAN_APPROVAL",
    "diffs": [{"id": "ORD-101", "campo": "prioridad", "valor_actual": "media", "valor_propuesto": "alta"}]
  }
}
-> Verificación intermedia en BD: ORD-101.prioridad == 'media' (0 mutaciones antes de aprobar).

## Fase 2 — Confirmación Humana (POST /cowork/approve)
- Entrada: {"proposal_id": "HITL-8F3A19C2", "approved": true, "reviewed_by": "operador_humano"}
- Salida MCP: {"status": "COMMITTED", "json_patch": [{"op": "replace", "path": "/records/ORD-101/prioridad", "value": "alta"}]}
- Caso negativo: con approved=false devuelve CANCELLED_BY_HUMAN y la BD permanece intacta.
````

**CÓMO PEDÍRSELO A TU IA PARA CO-WORK (COPIAR Y PEGAR)**

```text
"Identificá todas las operaciones sensibles de mi proyecto (escritura/borrado en BD, envíos externos o comandos de hardware). Dividí cada una en 2 MCP Tools con esquemas Pydantic: (1) una tool de propuesta que calcula el Diff exacto (valor_actual vs. valor_propuesto) y pausa con proposal_id en estado AWAITING_HUMAN_APPROVAL sin tocar la BD, y (2) una tool de confirmación que solo persiste si recibe approved=true y devuelve JSON Patch. Documentá ambos casos (aprobado y rechazado) en PRUEBA_3_FRENO_HITL_DIFF.md."
```

## 4. Prueba 4: Trazabilidad Completa + Resiliencia Multi-Proveedor (20 pts)

### Explicación

En sistemas agénticos de producción, no alcanza con que una demo funcione una vez: el software debe ser auditable y resiliente ante fallos de proveedores o límites de cuota (HTTP 429). La Prueba 4 evalúa dos pilares complementarios. Primero, la Trazabilidad Punta a Punta: cada ciclo Co-Work debe dejar un registro inmutable y verificable (en archivo audit_trace.jsonl o tabla SQL en PostgreSQL 16) que encadene timestamp, selected_ids, Skill cargada, MCP Tool invocada, identidad del humano que aprobó/rechazó el HITL y el JSON Patch persistido.

Segundo, la Soberanía y Resiliencia Multi-Proveedor: el código de negocio nunca debe quedar acoplado a una API propietaria única ni contener claves hardcodeadas. Utilizando el SDK estándar compatible con OpenAI (llm_router.py), el equipo configura en .env su proveedor principal (Ollama local si cuenta con PC potente/GPU, Groq para baja latencia cloud, OpenRouter o Hugging Face) y una cadena automática FALLBACK_CHAIN. Si un proveedor agota cuota o falla la red, el router conmuta al siguiente sin romper la UI. En Git/ZIP solo se entrega .env.example.

**Ejemplo Modelo — PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md**

````markdown
# PRUEBA 4 — TRAZABILIDAD PUNTA A PUNTA + MULTI-PROVEEDOR

## 1. Registro Auditable Generado (audit_trace.jsonl)
{"ts":"2026-12-02T15:10:02Z","stage":"HITL_PROPOSAL_CREATED","proposal_id":"HITL-8F3A19C2","selected_ids":["ORD-101"],"skill":"ajustar_registro"}
{"ts":"2026-12-02T15:10:19Z","stage":"MCP_TOOL_COMMITTED","proposal_id":"HITL-8F3A19C2","reviewed_by":"operador_humano","json_patch":[{"op":"replace","path":"/records/ORD-101/prioridad","value":"alta"}]}

## 2. Estrategia Multi-Proveedor y Fallback (.env.example — Sin Credenciales Reales)
LLM_PROVIDER=ollama
FALLBACK_CHAIN=ollama,groq,openrouter,huggingface
- Si Ollama no está encendido o Groq devuelve HTTP 429 -> rotación automática al siguiente proveedor.
- Verificación Anti-Leak: git status confirma que .env está en .gitignore y nunca se commitea.
````

**CÓMO PEDÍRSELO A TU IA PARA CO-WORK (COPIAR Y PEGAR)**

```text
"Agregá un logger de trazabilidad en audit_trace.jsonl (o tabla PostgreSQL) que registre en cada operación: timestamp, selected_ids, skill_loaded, mcp_tool, decisión HITL (reviewed_by) y json_patch aplicado. Conectá el motor de razonamiento usando llm_router.py compatible con Ollama, Groq, OpenRouter y Hugging Face mediante .env y FALLBACK_CHAIN. Verificá que .env esté en .gitignore, generá .env.example limpio y documentá la evidencia en PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md."
```

**PROMPT MAESTRO INTEGRADOR — AUDITORÍA FINAL ANTES DE ARMAR EL INFORME (15–20 CARILLAS)**

```text
"Actuá como auditor estricto del Filtro Gandalf sobre mi proyecto de Entrega 2. Revisá los archivos PRUEBA_1 a PRUEBA_4, mi AGENT_BOOTSTRAP.md, mis SKILL.md, mi servidor FastMCP y mi .env.example. Señalá cualquier botón ciego remanente, cualquier mutación sin Freno HITL o cualquier credencial expuesta. Luego generá el índice estructurado para mi Informe Técnico (15 a 20 carillas) y verificá que el .zip/repositorio quede limpio y reproducible."
```

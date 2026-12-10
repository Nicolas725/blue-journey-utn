# Entrega final

> Fuente: página del campus SCEU (UTN FRBA) — AGEDEINTART-2026-10-01: Entrega final | SCEU
> <https://campus-sceu.frba.utn.edu.ar/mod/assign/view.php?id=1816> (impresa el 2/12/26, 17:55)

[AGEDEINTART-2026-10-01](https://campus-sceu.frba.utn.edu.ar/course/view.php?id=32) / [Entrega final](https://campus-sceu.frba.utn.edu.ar/course/section.php?id=652) / Entrega final

- Apertura: sábado, 5 de diciembre de 2026, 00:00
- Cierre: domingo, 20 de diciembre de 2026, 23:59

## Entrega 2 — Co-Work Real ("Zero Blind Buttons")

**Objetivo:** Evolucionar el proyecto que diseñaste en la Entrega 1 integrando a la Inteligencia Artificial como **centro real de razonamiento y control del software**, eliminando el anti-patrón de "app CRUD con botones ciegos + chatbot decorativo".

**Cómo debe funcionar tu sistema:**

1. **Cero Botones Ciegos (UI ↔ Agente):** Ningún botón modifica datos ni acciona dispositivos a espaldas del agente. El humano selecciona elementos en pantalla y expresa su intención; la interfaz envía un payload estructurado (`{selected_ids, current_view, human_intent, constraints}`) y recibe vistas vivas o deltas (`JSON Patch`).
2. **Motor Multi-Proveedor Unificado:** Tu código usa el SDK estándar compatible con OpenAI para conectarse por `.env` a **Ollama** (local $0 si tenés PC potente), **Groq** (cloud ultra-rápido), **OpenRouter** o **Hugging Face**, combinando un SLM rápido como enrutador y fallback automático ante errores.
3. **Skills Progresivas (`SKILL.md`):** En lugar de un prompt gigante monolítico, definís al menos 2 Skills modulares (disparadores, reglas, tools autorizadas y criterio de validación) que se cargan bajo demanda según lo que el humano selecciona.
4. **Servidor `FastMCP` + Freno HITL:** Exponés el estado vivo del proyecto (BD, archivos o sensores/aparatos) como **MCP Resources** y toda acción mediante **MCP Tools** tipadas (Pydantic). Ante operaciones sensibles, la IA se detiene, muestra el **plan + diff exacto** y espera aprobación explícita humana antes de ejecutar.

## Criterios de Validación y Formato de Entrega — Entrega 2

El núcleo de la Entrega 2 consiste en definir con rigor el **diseño lógico de la arquitectura Co-Work Real** y el **método concreto de trabajo con la IA** para ubicarla en el centro de razonamiento del software (eliminando el anti-patrón de app CRUD con botones ciegos + chatbot decorativo), incorporando además el código del programa o prototipo funcional que el equipo logre plasmar.

Para aprobar se requiere un **mínimo de 70/100 puntos**, siendo **obligatorio superar las Pruebas 1 y 3 (eliminatorias)**:

1. **Cero Botones Ciegos — Apagado del Agente/MCP (30 pts · Eliminatoria):** Demostrar lógica y/o operativamente que, al detener el servidor MCP o desactivar el agente (`MCP_ENABLED=false`), ninguna mutación, guardado o generación central del sistema puede completarse por detrás. Si un botón sigue escribiendo directo a la base de datos o disparando scripts aislados, la prueba falla.
2. **Selección Contextual + Carga de Skill (25 pts):** Evidenciar cómo la selección del operador en pantalla (`selected_ids`, vista actual, intención breve y restricciones) es leída desde el estado compartido y activa dinámicamente la `SKILL.md` correspondiente (sin depender de un system prompt monolítico).
3. **Freno HITL con Diff Exacto antes de Mutar (25 pts · Eliminatoria):** Definir y demostrar que, ante cualquier operación sensible (modificar o borrar registros, enviar comunicaciones o accionar hardware), el agente detiene la ejecución (`interrupt()`), presenta el plan y el **diff exacto** (valor actual vs. valor propuesto) y aguarda aprobación humana explícita antes de invocar la MCP Tool.
4. **Trazabilidad Completa + Resiliencia Multi-Proveedor (20 pts):** Establecer y auditar el registro verificable punta a punta (`Selección Humana → Skill cargada → MCP Tool → Aprobación HITL → Estado persistido`, ej. `audit_trace.jsonl` o tabla SQL) junto con la configuración del motor de IA (`Ollama`, `Groq`, `OpenRouter` o `Hugging Face`) con esquema de fallback en `.env` y sin credenciales expuestas.

### Qué se entrega y en qué formato

- **Informe Técnico Obligatorio (15 a 20 carillas, en PDF o DOCX):** Debe incluir la Ficha Técnica de Entrega 2, el diseño lógico completo (diagramas, contratos JSON/Pydantic, `AGENT_BOOTSTRAP.md`, mínimo 2 `SKILL.md`, flujo HITL, estrategia de trabajo con la IA asistente) y la evidencia de las 4 pruebas.
- **Paquete Técnico / Programa (en `.zip` o enlace a GitHub / GitLab):** Todos los archivos lógicos generados (`SKILL.md`, `AGENT_BOOTSTRAP.md`, esquemas, `.env.example`, logs de trazabilidad) más el código del programa o prototipo funcional que hayan logrado implementar (sin credenciales reales).
- **Video Demostrativo (MP4 o enlace, 3–5 min):** Únicamente necesario para equipos que trabajen con **información confidencial** que no puedan exhibir en vivo ni adjuntar en el repositorio.

![Retrato ilustrado de un hombre con barba y anteojos](img/sceu_p3_1.png)

**PERO**

**NO ESTAN SOLOS**

5. [GUIAS - SOLUCIONES - CHISMES - YERBAS VARIAS](https://docs.google.com/document/d/18vHjWp8h8wX7vrU9UiEvcMskLHb3x7jW/edit?usp=drive_link&ouid=112029456197338854588&rtpof=true&sd=true)

## Estado de la entrega

|  |  |
| --- | --- |
| Estado de la entrega | Todavía no se han realizado envíos |
| Estado de la calificación | Sin calificar |
| Tiempo restante | 18 días 6 horas restante |
| Última modificación | - |
| Comentarios de la entrega | Comentarios (0) |

Saltar a actividad

[‹ Sección anterior](https://campus-sceu.frba.utn.edu.ar/course/section.php?id=629)

---

Universidad Tecnológica Nacional, Facultad Regional Buenos Aires. Formación continua y a distancia desde 1959.

**INSTITUCIÓN**

- [UTN FRBA](https://www.frba.utn.edu.ar/)
- [Secretaría de Cultura y Extensión](https://sceu.frba.utn.edu.ar/)
- [Cursos y Diplomaturas](https://campus-sceu.frba.utn.edu.ar/cursos)
- [Universidad Tecnológica Nacional](https://www.utn.edu.ar/)

**CAMPUS**

- [Todos los cursos](https://campus-sceu.frba.utn.edu.ar/course/index.php)
- [Área personal](https://campus-sceu.frba.utn.edu.ar/my/)
- [Calendario](https://campus-sceu.frba.utn.edu.ar/calendar/view.php)
- [Mi perfil](https://campus-sceu.frba.utn.edu.ar/user/profile.php)

**CONTACTO**

- Medrano 951, CABA
- [+54 9 11 2329-4023](https://wa.me/5491123294023)
- [cursos@sceu.frba.utn.edu.ar](mailto:cursos@sceu.frba.utn.edu.ar)

© 2026 Universidad Tecnológica Nacional — Buenos Aires. Todos los derechos reservados.

Desarrollado por [DigitalArts](https://bydigitalarts.com/)

Usted se ha identificado como Nicolás Collovati (Cerrar sesión)

Descargar la app para dispositivos móviles

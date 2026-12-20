# Blue Journey — Trabajo Final / Entrega 2 (UTN FRBA)

Repositorio de trabajo del equipo **Blue Journey** para la **Entrega 2 ("Co-Work Real — Zero Blind Buttons")** de la Cátedra de Inteligencia Artificial Agéntica (Nivel 3, UTN FRBA).

- **Equipo y roles base (Entrega 1 v2):**
  - **Lucas Gabriel Vallejos:** Negocio
  - **Nicolás Collovati:** Datos
  - **Juan Manuel Alvares:** Arquitectura y Lógica
- **Ventana oficial en SCEU:** sábado `05/12/2026 00:00` → sábado `26/12/2026 23:59` *(extendida el 20/12; el cierre original era el domingo `20/12/2026 23:59`)* *(recordar según Clase 8: cada integrante debe subir la entrega individualmente al formulario del campus para cargar la nota)*.

---

## Estructura de referencia en esta carpeta

Toda la documentación está en Markdown dentro de [`docs/`](docs/) (los PDF/DOCX originales quedan en el historial de git, commit `a34eed1`).

- **[`docs/consignas_y_referencias/`](docs/consignas_y_referencias/)** — Consignas, guías y criterios oficiales del curso:
  - [`Entrega_final_SCEU.md`](docs/consignas_y_referencias/Entrega_final_SCEU.md) — Consigna oficial de Entrega 2, fechas, formato y rúbrica (mín. 70/100 pts; Pruebas 1 y 3 eliminatorias).
  - [`ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md`](docs/consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md) — Guía modelo del Filtro Gandalf (Pruebas 1 a 4) y prompts de Co-Work.
  - [`GUIA_SOTA_2027_RAG_CAG_KAG_CACHE_CPU_Y_PROMPTS.md`](docs/consignas_y_referencias/GUIA_SOTA_2027_RAG_CAG_KAG_CACHE_CPU_Y_PROMPTS.md) — Referencia técnica SOTA 2027 (Jev + RAG, CAG, KAG, caché multinivel, SLMs en CPU y Zero Blind Buttons).
  - [`Resumen_Clase_8.md`](docs/consignas_y_referencias/Resumen_Clase_8.md) — Resumen de la Clase 8 (Zero Buttons, RAG/CAG/KAG, carga dinámica de skills, HITL y pautas de entrega).
- **[`docs/entregas/entrega_1/`](docs/entregas/entrega_1/)** — Línea base consolidada de nuestro proyecto:
  - [`Entrega_1_N3_Blue_Journey_v2.md`](docs/entregas/entrega_1/Entrega_1_N3_Blue_Journey_v2.md)
- **[`docs/entregas/entrega_2/`](docs/entregas/entrega_2/)** — Carpeta de trabajo y entregables de la Entrega 2:
  - [`HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md`](docs/entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md) — Diagnóstico de brechas, checklist completo en 5 fases, propuesta de división de tareas y decisiones abiertas.

---

## Seguridad y control de versiones

- Nunca guardar credenciales reales dentro de esta carpeta (`.env` ya está ignorado en [`.gitignore`](.gitignore); dejar fuera archivos locales como `Credenciales/`).
- Si antes del cierre deciden no subir al remoto final los archivos de `docs/consignas_y_referencias/` o `docs/entregas/entrega_1/`, alcanza con agregarlos a `.gitignore` antes de empaquetar.

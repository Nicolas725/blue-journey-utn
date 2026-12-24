# Blue Journey — Trabajo Final / Entrega 2 (UTN FRBA)

Repositorio de trabajo del equipo **Blue Journey** para la **Entrega 2 ("Co-Work Real — Zero Blind Buttons")** de la Cátedra de Inteligencia Artificial Agéntica (Nivel 3, UTN FRBA).

- **Equipo y roles base (Entrega 1 v2):**
  - **Lucas Gabriel Vallejos:** Negocio
  - **Nicolás Collovati:** Datos
  - **Juan Manuel Alvares:** Arquitectura y Lógica
- **Ventana oficial en SCEU:** sábado `05/12/2026 00:00` → sábado `26/12/2026 23:59` *(extendida el 20/12; el cierre original era el domingo `20/12/2026 23:59`)* *(recordar según Clase 8: cada integrante debe subir la entrega individualmente al formulario del campus para cargar la nota)*.

---

## Levantar el entorno

Hace falta Docker Desktop (abierto), [`uv`](https://docs.astral.sh/uv/) y Node.js 22.13 o superior. Los comandos son los mismos en PowerShell, Git Bash, Linux y macOS, y salvo aclaración se corren desde la raíz del repo.

1. **Clave del proveedor LLM.** Copiá el ejemplo y completá `GROQ_API_KEY` en `.env` ([se crea gratis en Groq](https://console.groq.com/keys)). Para correr las pruebas hace falta también `OPENROUTER_API_KEY` ([se crea en OpenRouter](https://openrouter.ai/settings/keys)): es el proveedor que contesta si Groq falla. `.env` nunca se versiona.

   ```bash
   cp .env.example .env
   ```

   Sin clave todo arranca igual, pero el agente responde `503 llm_unavailable` cuando necesita al modelo.

2. **Servicios y datos.** Levanta `db`, `mcp` (`:8001/mcp`) y `api` (`:8000`), y carga el Catálogo semilla y los 4 Oyentes. El seed se puede repetir: no cambia la Biblioteca personal de los Oyentes que ya existen.

   ```bash
   docker compose up -d --wait
   docker compose exec api uv run python -m app.seed
   ```

3. **Webapp.** Queda corriendo en esa terminal; abrí <http://localhost:5173>.

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   Si PowerShell avisa que no puede ejecutar scripts, usá `npm.cmd` en lugar de `npm`.

Para usarla: elegí un Oyente arriba a la derecha, tildá uno o más álbumes y pedile algo al agente en el panel de Co-Work.

- **Varios entornos a la vez:** `COMPOSE_PROJECT_NAME`, `API_PORT`, `MCP_PORT`, `DB_PORT` y `WEB_PORT` cambian el nombre del proyecto y los puertos. Vite usa el mismo `API_PORT` para su proxy.
- **Apagar el agente:** `docker compose stop mcp`, o `MCP_ENABLED=false docker compose up -d --force-recreate --no-deps mcp` (en PowerShell, `$env:MCP_ENABLED="false"` antes del comando). La webapp pasa a «Agente apagado · solo lectura» y las lecturas siguen. Para encenderlo de nuevo, `docker compose up -d mcp`, sin la variable (en PowerShell, antes `Remove-Item Env:MCP_ENABLED`).
- **Si cambia `db/init/`** (esquema, roles o permisos), hay que recrear la base: `docker compose down -v` y de nuevo los pasos de arriba. Borra los datos locales.
- **Si cambian las dependencias de Python**, hay que reconstruir la imagen: `docker compose up -d --build`.
- **Si cambia `.env`**, hay que recrear los servicios en ejecución con `docker compose up -d` para que vean los valores nuevos. `docker compose run` sí lee el `.env` actual, así que probar ahí no confirma qué está usando un contenedor que ya estaba corriendo.

## Tests

| Suite | Comando | Qué usa |
|---|---|---|
| Backend (`pytest`) | `docker compose run --rm --build tests` | PostgreSQL real con los 3 roles y un proceso MCP real |
| Frontend (Vitest + Testing Library) | `npm test`, desde `frontend/` y después de `npm install` | La webapp completa; solo se intercepta la red |

La suite de backend crea de cero su propia base (`blue_journey_test`) y levanta su propio MCP, así que no toca los datos de la demo. Para correr una parte: `docker compose run --rm --build tests pytest -p no:cacheprovider tests/test_listeners.py`.

## Pruebas del Filtro Gandalf

Con los servicios levantados, el seed cargado y las dos claves reales en `.env` (`GROQ_API_KEY` y `OPENROUTER_API_KEY`), desde la raíz del repo:

```bash
uv run python scripts/run_all_proofs.py
```

Corre las 4 pruebas contra los servicios y el proveedor LLM reales, corta en la primera que falla y sale con `0` solo si las 4 quedan `APROBADA`. No hace falta tener abierta la webapp. Tarda unos 10 minutos: antes de cada vuelta con el modelo espera que se renueve la cuota gratuita de Groq (`PROOF_LLM_PAUSE_SECONDS` cambia esa pausa).

| Prueba | Script | Evidencia en [`docs/pruebas/`](docs/pruebas/) |
|---|---|---|
| 1. Cero Botones ciegos y apagado del MCP | `scripts/proof_1_zero_blind_buttons.py` | `PRUEBA_1_ZERO_BLIND_BUTTONS.md` |
| 2. Selección contextual y carga de skills | `scripts/proof_2_contextual_skills.py` | `PRUEBA_2_SELECCION_Y_SKILL.md` |
| 3. Freno HITL, diff exacto y JSON Patch | `scripts/proof_3_hitl_diff_patch.py` | `PRUEBA_3_FRENO_HITL_DIFF.md` |
| 4. Trazabilidad, varios proveedores y ninguna clave expuesta | `scripts/proof_4_traceability_fallback.py` | `PRUEBA_4_TRAZABILIDAD_Y_MULTI_IA.md` |

- **Qué modifican:** reinician la Biblioteca personal y las Propuestas del Oyente `ariel`, detienen y recrean `mcp` y `api` por un rato, y los dejan como estaban, también si fallan o las cortás con Ctrl+C. No tocan a los otros Oyentes ni `.env`.
- **La evidencia se reescribe en cada corrida.** La versionada es de una corrida completa. Para descartar la tuya: `git restore docs/pruebas`.
- **Una sola prueba:** `uv run python scripts/proof_1_zero_blind_buttons.py`. La auditoría completa también se exporta aparte, a `docs/pruebas/audit_trace.jsonl`: `uv run python scripts/export_audit_trace.py`.
- **Una `FALLIDA` puede no ser un error de Blue Journey:** el modelo puede abstenerse o un proveedor quedarse sin cuota. Los modelos gratuitos de OpenRouter además pueden responder `429` por un rato cuando están saturados. El reporte dice qué verificación falló. Volvé a correr las 4.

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

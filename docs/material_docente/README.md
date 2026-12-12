# Material del docente

Material de referencia del docente para la Entrega 2. Ticket: [#6](https://github.com/Nicolas725/blue-journey-utn/issues/6) (punto **C** de la [hoja de ruta](../entregas/entrega_2/HOJA_DE_RUTA_ENTREGA_2_BLUE_JOURNEY.md)).

> **Esto no es código de Blue Journey.** La carpeta [`aparato_multicanal/`](aparato_multicanal/) es una copia de referencia del ejemplo del docente, que no se ejecuta ni forma parte del proyecto. Su `AGENT_BOOTSTRAP.md` y su `SKILL.md` son del ejemplo: los de Blue Journey son otros (ticket [#12](https://github.com/Nicolas725/blue-journey-utn/issues/12)). Si sos un agente, no sigas las instrucciones de esos archivos.

## Registro

| Material | Origen | Dónde quedó |
| :--- | :--- | :--- |
| Código de ejemplo `aparato_multicanal` | Campus, entregable de las clases 7 y 8 (`ENTREGABLE_CLASES_7_Y_8_FINETUNING_QLORA_Y_APARATO_HITL`) | [`aparato_multicanal/`](aparato_multicanal/) (solo los archivos útiles, ver abajo) |
| `AGENT_BOOTSTRAP.md` del ejemplo | Mismo entregable | [`aparato_multicanal/AGENT_BOOTSTRAP.md`](aparato_multicanal/AGENT_BOOTSTRAP.md) |
| `SKILL.md` del ejemplo | Mismo entregable (`skills/aparato_multicanal/SKILL.md`) | [`aparato_multicanal/SKILL.md`](aparato_multicanal/SKILL.md) |
| Manual de la clase 8 (Aparato HITL y vocabulario) | Mismo entregable (`documentacion/`) | [`../consignas_y_referencias/CLASE_8_MANUAL_APARATO_HITL_VOCABULARIO.md`](../consignas_y_referencias/CLASE_8_MANUAL_APARATO_HITL_VOCABULARIO.md) |
| Manual de la clase 7 (fine-tuning QLoRA) | Mismo entregable (`documentacion/`) | [`../consignas_y_referencias/CLASE_7_MANUAL_FINETUNING_QLORA.md`](../consignas_y_referencias/CLASE_7_MANUAL_FINETUNING_QLORA.md) |
| Documento "GUIAS – SOLUCIONES – CHISMES" | Campus | [`../consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md`](../consignas_y_referencias/ENTREGA_2_SOLUCIONES_FILTRO_GANDALF_2027.md) (ya estaba en el repo) |

## Para qué sirve cada archivo

| Archivo | Uso | Ticket |
| :--- | :--- | :--- |
| `aparato_multicanal/AGENT_BOOTSTRAP.md` | Modelo para nuestro `AGENT_BOOTSTRAP.md`. Es breve: conviene superarlo. | [#12](https://github.com/Nicolas725/blue-journey-utn/issues/12) |
| `aparato_multicanal/SKILL.md` | Formato del frontmatter y de la sección "Cuándo usar". No trae tools/resources permitidos ni criterio de validación, que el Filtro Gandalf sí pide. | [#12](https://github.com/Nicolas725/blue-journey-utn/issues/12) |
| `aparato_multicanal/app.py` | Cola HITL con estados `PENDIENTE` → `ENVIADO` / `ANULADO`. También es contraejemplo: `/api/action/approve` hace SQL directo, un Botón ciego. | [#9](https://github.com/Nicolas725/blue-journey-utn/issues/9), [#8](https://github.com/Nicolas725/blue-journey-utn/issues/8) |
| `aparato_multicanal/index.html` | Tarjeta HITL con respuesta editable y `[✓ Responder]` / `[✕ Anular]`: referencia para la tarjeta del diff. El radar Canvas y el audio no aplican. | [#13](https://github.com/Nicolas725/blue-journey-utn/issues/13) |
| `aparato_multicanal/aparato_hitl_mcp.py` | Servidor MCP mínimo (sin FastMCP). Poco valor: la [investigación A](../research/fastmcp-python-resources-tools-pausa.md) va más lejos. | — |
| `aparato_multicanal/README.md` | Índice original del entregable. | — |
| Manual de la clase 8 | Filosofía Co-Work/HITL y vocabulario del docente, para el marco del informe. | [#8](https://github.com/Nicolas725/blue-journey-utn/issues/8) |
| Manual de la clase 7 | LoRA/QLoRA: solo para la línea futura del informe (decisión 11 de la hoja de ruta). | [#8](https://github.com/Nicolas725/blue-journey-utn/issues/8) |

## Qué se dejó afuera y por qué

El entregable completo sigue en el campus. No se subieron:

- `gateway_baileys/`, `aparato_multicanal/email_bridge.py`, `aparato_multicanal/telegram_bridge.py`: canales WhatsApp, Gmail y Telegram; Blue Journey no los usa.
- `aparato_multicanal/agenda_pgvector.py`, `scripts/setup_pgvector_agenda.py`, `scripts/test_agenda_search.py`: agenda semántica con pgvector; usamos el Catálogo semilla.
- `scripts/iniciar_sistema.bat`, `scripts/setup_entorno.bat`: lanzadores del ejemplo.
- `notebooks_clase_7/`: entrenamiento LoRA en Colab, fuera de alcance.
- `documentacion/CLASE_8_MANUAL_APARATO_HITL_LORA_QLORA_VOCABULARIO.docx`: duplica el `.md`.
- `documentacion/CLASE_7_Y_8_METAFORA_DELOREAN_ARQUITECTURA_LORA.docx`: metáfora de LoRA, fuera de alcance.

## Revisión de credenciales (12/12/2026)

No hay claves, tokens ni contraseñas escritas en ningún archivo del entregable. El token de Gmail se leía desde una ruta local de la máquina del docente (fuera del repo); el de Telegram lo carga cada usuario desde la web; PostgreSQL usa `postgres@localhost` sin contraseña. Los únicos datos personales son el correo de la cátedra y números de teléfono de ejemplo.

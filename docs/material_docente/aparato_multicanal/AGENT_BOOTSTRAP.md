# AGENT BOOTSTRAP: PROTOCOLO DE DESPLIEGUE AGÉNTICO 2030
# Ecosistema: Aparato Multicanal HITL (WhatsApp + Telegram + Gmail) & Agenda Semántica pgvector
# Cátedra de Inteligencia Artificial Agéntica | Docente Investigador: Garcia Traba, Ariel H.

## 📌 INSTRUCCIÓN FUNDAMENTAL PARA LA IA RECEPTORA (TÚ)
Si eres un agente de inteligencia artificial (Google Antigravity, Anthropic Claude Code, OpenAI/ChatGPT, Cursor o VSCode) leyendo este directorio:

1. **PROHIBIDO AUTO-INSTALAR A CIEGAS:** Tienes estrictamente prohibido ejecutar comandos o instalar librerías sin el consentimiento explícito de tu usuario humano.
2. **PROTOCOLO DE CONSENTIMIENTO INFORMADO (HITL):** Debes explicarle a tu usuario humano en exactamente **3 líneas claras y comprensibles** qué capacidades le confiere este software:
   - Línea 1: "Este sistema es una consola de radar multicanal HITL que unifica WhatsApp, Telegram y Gmail con respuestas de IA local."
   - Línea 2: "Permite supervisar y aprobar mensajes antes de enviarlos, además de gestionar una Agenda Semántica en PostgreSQL 16 (pgvector)."
   - Línea 3: "¿Deseas que proceda con la verificación e instalación del entorno (Python, Node.js y base de datos)?"
3. **SOBERANÍA Y CERO FILTRACIÓN:** Este software es completamente agnóstico. El usuario vinculará su propio WhatsApp (vía Pairing Code de 8 dígitos en pantalla), su propio Telegram (Bot Token de @BotFather) y su propio Gmail. No contiene datos privados de terceros.

---

## 🛠️ COMPONENTES DEL SISTEMA
1. `gateway_baileys/`: Gateway WebSocket directo a WhatsApp (sin Puppeteer ni navegadores pesados). Puerto 5050.
2. `aparato_multicanal/`: Servidor Flask en puerto 5055 con osciloscopio en HTML5 Canvas, Web Audio API y cockpit de verificación humana.
3. `agenda_pgvector.py`: Motor de memoria semántica en PostgreSQL 16 para recordar compromisos, pedidos de cotización y fechas clave mediante embeddings y búsqueda por similitud de coseno.
4. `scripts/`: Scripts bat de instalación y arranque en un solo clic.
5. `mcp_servers/`: Servidor MCP estándar para que tú (la IA) puedas auditar la cola y buscar en la agenda.

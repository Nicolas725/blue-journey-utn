# Aparato Multicanal HITL | WhatsApp, Telegram, Gmail & Agenda Semántica pgvector
**Cátedra de IA Agéntica 2026 | Prof. Ariel H. García Traba**

Consola táctica de telemetría, osciloscopio en HTML5 Canvas con Web Audio API y verificación humana en el bucle (Human-in-the-Loop) con persistencia en PostgreSQL 16 y motor de agenda vectorial.

---

## 🚀 Puesta en Marcha Rápida (3 Pasos)

### 1. Instalar Dependencias
Ejecuta con doble clic:
```cmd
scripts\setup_entorno.bat
```

### 2. Iniciar el Sistema
Ejecuta con doble clic:
```cmd
scripts\iniciar_sistema.bat
```
El sistema levantará:
- Gateway Baileys (WhatsApp) en: `http://localhost:5050`
- Consola Canvas HITL en: `http://localhost:5055`

### 3. Vincular tus Canales (Directo desde la Web)
Abre en tu navegador `http://localhost:5055`:
- **WhatsApp:** Haz clic en `[📱 WhatsApp]`, escribe tu número con código de país (ej: `54911...`), pulsa "Obtener Código" y tipea el código de 8 dígitos en tu celular (WhatsApp -> Dispositivos vinculados -> Vincular con número de teléfono).
- **Telegram:** Haz clic en `[✈️ Telegram]` y pega el Token que te dio `@BotFather`.
- **Gmail:** Haz clic en `[📬 Sync Emails Reales]` para autenticar tu cuenta.

---

## 🧠 Agenda Semántica con pgvector
El sistema cuenta con una base de datos vectorial en PostgreSQL 16 que extrae automáticamente compromisos y pedidos de los chats.
Para realizar búsquedas semánticas interactivas:
```cmd
python scripts\test_agenda_search.py
```
Permite consultar en lenguaje natural: *"¿quién me consultó sobre cotización de productos o fechas de entrega?"*.

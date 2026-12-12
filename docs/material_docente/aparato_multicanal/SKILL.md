---
name: aparato-multicanal-hitl
description: Permite al Agente auditar la cola de mensajes en tiempo real, supervisar el radar Canvas y gestionar la Agenda Semántica en PostgreSQL 16.
---

# Skill: Aparato Multicanal HITL & Agenda Semántica

## Cuándo usar esta Skill
Úsala cuando el usuario solicite:
- Consultar los mensajes pendientes de WhatsApp, Telegram o Email.
- Aprobar o editar una respuesta generada por la IA local.
- Buscar compromisos, pedidos de cotización o fechas en la Agenda Semántica.
- Conectar o verificar el estado de los canales de comunicación.

## Herramientas y Scripts
- Servidor Flask: `http://localhost:5055`
- Gateway Baileys: `http://localhost:5050`
- Base de datos: PostgreSQL 16 (`omnichannel_hitl_queue` y `agenda_semantica`).

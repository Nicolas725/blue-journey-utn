"""
SERVIDOR MCP: APARATO MULTICANAL HITL & AGENDA SEMÁNTICA
Permite a cualquier Agente IA (Antigravity, Claude Code, Cursor) interactuar con la consola.
"""

import json
import sys
import psycopg
from psycopg.rows import dict_row

DB_PARAMS = {
    "dbname": "polydim_active_db",
    "user": "postgres",
    "host": "localhost",
    "port": 5432
}

def listar_pendientes():
    conn = psycopg.connect(**DB_PARAMS, row_factory=dict_row)
    cur = conn.cursor()
    cur.execute("SELECT id, channel, sender_name, incoming_text, ai_response, status FROM omnichannel_hitl_queue WHERE status = 'PENDIENTE' ORDER BY id DESC LIMIT 10;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def buscar_agenda(tema):
    conn = psycopg.connect(**DB_PARAMS, row_factory=dict_row)
    cur = conn.cursor()
    cur.execute("SELECT id, contact_name, contact_channel, topic, action_item, status FROM agenda_semantica ORDER BY id DESC LIMIT 10;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

if __name__ == "__main__":
    print(json.dumps({"status": "MCP Aparato Activo", "pendientes": listar_pendientes()}))

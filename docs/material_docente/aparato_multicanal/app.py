"""
APARATO MULTICANAL EN FLASK CON HTML5 CANVAS Y TIEMPO REAL ULTRA-ESTABLE
Canales integrados: WhatsApp (Baileys), Telegram (Bot API), Email (Gmail API).
Persistencia: PostgreSQL 16 (polydim_active_db).
Motor de inferencia: Ollama en silicio local (whatsapp-specialist / qwen).
Puente Real de Correo: E:\\email_AGY (cursos.ai.agt@gmail.com).
"""

import os
import json
import time
import urllib.request
import threading
from datetime import datetime
from flask import Flask, render_template, request, jsonify
import psycopg
from psycopg.rows import dict_row

from email_bridge import send_real_email, fetch_real_unread_emails
from telegram_bridge import get_telegram_status, send_telegram_message, poll_telegram_updates, load_config as load_tg_config, save_config as save_tg_config

app = Flask(__name__)

state = {
    "auto_mode": False
}

DB_PARAMS = {
    "dbname": "polydim_active_db",
    "user": "postgres",
    "host": "localhost",
    "port": 5432
}

_db_conn = None
_db_lock = threading.Lock()

def get_db():
    global _db_conn
    with _db_lock:
        if _db_conn is None or _db_conn.closed:
            _db_conn = psycopg.connect(**DB_PARAMS, row_factory=dict_row, autocommit=True)
        return _db_conn

def consultar_slm(channel, incoming_text, sender_name, subject=""):
    if channel == "EMAIL":
        prompt = (
            f"Actúa como asistente académico formal de Ariel. Responde al siguiente correo de '{sender_name}' "
            f"con asunto '{subject}'. Tu respuesta DEBE ser concisa (1 o 2 párrafos claros) y terminar OBLIGATORIAMENTE "
            f"con esta firma exacta sin agregar ningún otro dato:\n\n"
            f"Docente investigador independiente Garcia Traba, Ariel H\n\n"
            f"Correo recibido:\n{incoming_text}"
        )
    elif channel == "TELEGRAM":
        prompt = (
            f"Eres el asistente de Telegram de Ariel. Responde a '{sender_name}' en 2 a 3 oraciones breves, "
            f"claras y con 1 emoji. Si pide código o temas no relacionados a la cátedra o atención, recházalo cortésmente en 1 frase.\n\n"
            f"Mensaje entrante:\n{incoming_text}"
        )
    else: # WHATSAPP
        prompt = (
            f"Eres el asistente especializado de WhatsApp. Responde al mensaje de '{sender_name}' en exactamente 2 o 3 oraciones cortas, "
            f"tono amable y 1 emoji. Si solicita programación, código o cosas ajenas, rechaza cordialmente en 1 oración.\n\n"
            f"Mensaje entrante:\n{incoming_text}"
        )

    try:
        data = json.dumps({
            "model": "whatsapp-specialist",
            "prompt": prompt,
            "stream": False
        }).encode("utf-8")

        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            res_json = json.loads(resp.read().decode("utf-8"))
            return res_json.get("response", "").strip()
    except Exception as e:
        print(f"[!] Error al consultar Ollama: {e}")
        if channel == "EMAIL":
            return (
                f"Estimado/a {sender_name},\n\nHemos recibido su consulta y estamos procesándola a la brevedad.\n\n"
                f"Docente investigador independiente Garcia Traba, Ariel H"
            )
        elif channel == "TELEGRAM":
            return f"Hola {sender_name}, gracias por escribir. Te responderemos pronto. ✈️"
        return "¡Hola! Gracias por comunicarte. En breve te respondemos. 😊"

def process_message_ingest(channel, sender, sender_name, subject, incoming_text, msg_id=None):
    if not msg_id:
        msg_id = f"{channel.lower()}_{int(time.time()*1000)}"

    ai_response = consultar_slm(channel, incoming_text, sender_name, subject)

    current_auto = state["auto_mode"]
    status = "AUTO_ENVIADO" if current_auto else "PENDIENTE"
    processed_at_clause = "NOW()" if current_auto else "NULL"

    # Auto-despacho en modo autónomo
    if current_auto:
        if channel == "EMAIL" and "@" in sender:
            send_real_email(sender, subject, ai_response)
        elif channel == "WHATSAPP":
            try:
                post_data = json.dumps({"to": sender, "text": ai_response}).encode("utf-8")
                req = urllib.request.Request("http://127.0.0.1:5050/api/send", data=post_data, headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(req, timeout=3)
            except Exception as e:
                print("[!] Error auto-enviando WhatsApp:", e)
        elif channel == "TELEGRAM":
            send_telegram_message(sender, ai_response)

    conn = get_db()
    with conn.cursor() as cur:
        query = f"""
            INSERT INTO omnichannel_hitl_queue 
            (msg_id, channel, sender, sender_name, subject, incoming_text, ai_response, status, mode, processed_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, {processed_at_clause})
            ON CONFLICT (msg_id) DO UPDATE SET ai_response = EXCLUDED.ai_response
            RETURNING id, created_at;
        """
        cur.execute(query, (msg_id, channel, sender, sender_name, subject, incoming_text, ai_response, status, "AUTO" if current_auto else "MANUAL"))
        inserted = cur.fetchone()

    return {
        "id": inserted["id"],
        "msg_id": msg_id,
        "channel": channel,
        "sender": sender,
        "sender_name": sender_name,
        "subject": subject,
        "incoming_text": incoming_text,
        "ai_response": ai_response,
        "status": status,
        "mode": "AUTO" if current_auto else "MANUAL",
        "created_at": inserted["created_at"].isoformat()
    }

# --- RUTAS DE VISTA ---

@app.after_request
def add_header(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/stream")
def stream_placeholder():
    return ("", 204)

@app.route("/api/status")
def get_status():
    return jsonify({
        "auto_mode": state["auto_mode"],
        "server_time": time.time()
    })

# --- APIS REST ---

@app.route("/api/whatsapp-status", methods=["GET"])
def get_whatsapp_status():
    try:
        req = urllib.request.Request("http://127.0.0.1:5050/api/status")
        with urllib.request.urlopen(req, timeout=2) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return jsonify(data)
    except Exception as e:
        return jsonify({"connected": False, "pairingCode": None, "error": str(e)})

@app.route("/api/whatsapp-request-code", methods=["POST"])
def request_whatsapp_code():
    data = request.json or {}
    try:
        post_data = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(
            "http://127.0.0.1:5050/api/request-code",
            data=post_data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            return jsonify(res_data)
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/telegram-status", methods=["GET"])
def get_telegram_status_endpoint():
    status = get_telegram_status()
    return jsonify(status)

@app.route("/api/telegram-config", methods=["POST"])
def set_telegram_config_endpoint():
    data = request.json or {}
    token = data.get("token", "").strip()
    cfg = load_tg_config()
    cfg["token"] = token
    save_tg_config(cfg)
    status = get_telegram_status()
    return jsonify(status)

@app.route("/api/sync-real-emails", methods=["POST"])
def sync_real_emails():
    try:
        real_emails = fetch_real_unread_emails()
        added_items = []
        for em in real_emails:
            item = process_message_ingest(
                channel="EMAIL",
                sender=em["sender"],
                sender_name=em["sender_name"],
                subject=em["subject"],
                incoming_text=em["text"],
                msg_id=em["msg_id"]
            )
            added_items.append(item)
        return jsonify({"success": True, "count": len(added_items), "items": added_items})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/messages", methods=["GET"])
def get_messages():
    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM omnichannel_hitl_queue ORDER BY created_at DESC LIMIT 60;")
        rows = cur.fetchall()
    return jsonify(rows)

@app.route("/api/mode", methods=["POST"])
def toggle_mode():
    data = request.json or {}
    state["auto_mode"] = bool(data.get("auto", False))
    return jsonify({"success": True, "auto_mode": state["auto_mode"]})

@app.route("/api/ingest", methods=["POST"])
def ingest_message():
    data = request.json or {}
    item = process_message_ingest(
        channel=data.get("channel", "WHATSAPP").upper(),
        sender=data.get("sender", "Desconocido"),
        sender_name=data.get("sender_name", data.get("sender", "Desconocido")),
        subject=data.get("subject", ""),
        incoming_text=data.get("text", ""),
        msg_id=data.get("msg_id")
    )
    return jsonify({"success": True, "item": item})

@app.route("/api/action/approve", methods=["POST"])
def approve_message():
    data = request.json or {}
    item_id = data.get("id")
    approved_text = data.get("approved_text")

    conn = get_db()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM omnichannel_hitl_queue WHERE id = %s;", (item_id,))
        item = cur.fetchone()

        if not item:
            return jsonify({"error": "No encontrado"}), 404

        # Envío real según el canal
        if item["channel"] == "EMAIL" and "@" in item["sender"]:
            send_real_email(item["sender"], item["subject"] or "Respuesta Cátedra IA", approved_text)
        elif item["channel"] == "WHATSAPP":
            try:
                post_data = json.dumps({"to": item["sender"], "text": approved_text}).encode("utf-8")
                req = urllib.request.Request("http://127.0.0.1:5050/api/send", data=post_data, headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(req, timeout=3)
            except Exception as e:
                print("[!] Error reenviando a Baileys:", e)
        elif item["channel"] == "TELEGRAM":
            send_telegram_message(item["sender"], approved_text)

        cur.execute(
            "UPDATE omnichannel_hitl_queue SET ai_response = %s, status = 'ENVIADO', processed_at = NOW() WHERE id = %s RETURNING *;",
            (approved_text, item_id)
        )
        updated = cur.fetchone()

    return jsonify({"success": True, "item": updated})

@app.route("/api/action/cancel", methods=["POST"])
def cancel_message():
    data = request.json or {}
    item_id = data.get("id")

    conn = get_db()
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE omnichannel_hitl_queue SET status = 'ANULADO', processed_at = NOW() WHERE id = %s RETURNING *;",
            (item_id,)
        )
        updated = cur.fetchone()

    return jsonify({"success": True, "item": updated})

@app.route("/api/simulate", methods=["POST"])
def simulate():
    channel = (request.json or {}).get("channel", "WHATSAPP").upper()
    sim_cases = {
        "WHATSAPP": {
            "channel": "WHATSAPP",
            "sender": "+5491144445555",
            "sender_name": "Agustín (Alumno UTN)",
            "subject": "",
            "text": "Hola Ariel, ¿dónde encuentro el dataset de WhatsApp para la clase 7 de QLoRA?"
        },
        "TELEGRAM": {
            "channel": "TELEGRAM",
            "sender": "@marcos_dev",
            "sender_name": "Marcos Ingeniero",
            "subject": "",
            "text": "Buenas, una consulta sobre la configuración del subagente en Antigravity para el Capstone."
        },
        "EMAIL": {
            "channel": "EMAIL",
            "sender": "secretaria.academica@universidad.edu.ar",
            "sender_name": "Secretaría Académica",
            "subject": "Solicitud de Acta y Cronograma de Entregas 2026",
            "text": "Estimado Docente García Traba: Le solicitamos tenga a bien remitir el estado de actas y las fechas tentativas del examen integrador de la cátedra de Agentes Inteligentes."
        }
    }
    case = sim_cases.get(channel, sim_cases["WHATSAPP"])
    item = process_message_ingest(
        channel=case["channel"],
        sender=case["sender"],
        sender_name=case["sender_name"],
        subject=case["subject"],
        incoming_text=case["text"]
    )
    return jsonify({"success": True, "item": item})

# --- HILOS EN BACKGROUND (POLLERS TELEGRAM Y GMAIL) ---

def background_email_worker():
    """Chequeo periódico de correos reales cada 60 segundos."""
    while True:
        time.sleep(60)
        try:
            real_emails = fetch_real_unread_emails()
            for em in real_emails:
                process_message_ingest(
                    channel="EMAIL",
                    sender=em["sender"],
                    sender_name=em["sender_name"],
                    subject=em["subject"],
                    incoming_text=em["text"],
                    msg_id=em["msg_id"]
                )
        except Exception as e:
            pass

def background_telegram_worker():
    """Chequeo periódico de Telegram updates cada 5 segundos."""
    while True:
        time.sleep(5)
        try:
            poll_telegram_updates(lambda item_data: process_message_ingest(
                channel=item_data["channel"],
                sender=item_data["sender"],
                sender_name=item_data["sender_name"],
                subject=item_data["subject"],
                incoming_text=item_data["text"],
                msg_id=item_data["msg_id"]
            ))
        except Exception as e:
            pass

# Iniciar workers daemon
threading.Thread(target=background_email_worker, daemon=True).start()
threading.Thread(target=background_telegram_worker, daemon=True).start()

if __name__ == "__main__":
    print("==================================================================")
    print("  APARATO CANVAS MULTICANAL ACTIVO EN: http://localhost:5055")
    print("  WHATSAPP BAILEYS EN: http://localhost:5050")
    print("==================================================================")
    app.run(host="0.0.0.0", port=5055, debug=False, threaded=True)

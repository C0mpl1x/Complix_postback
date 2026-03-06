from flask import Flask, request, redirect
import requests
import sqlite3
from datetime import datetime

app = Flask(__name__)

# =========================
# CONFIG - CHANGE THESE
# =========================

BOT_TOKEN = "8339053117:AAG2giWSy8MG2LnEOYh_O3R4a06rbrMrhLY"
AFFILIATE_LINK = "https://1wuswz.com/casino"
POSTBACK_SECRET = "complix_secure_91823"

DB_NAME = "data.db"

# =========================
# DATABASE
# =========================

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS clicks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_id TEXT NOT NULL,
        clicked_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS postbacks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT UNIQUE,
        event_type TEXT NOT NULL,
        sub1 TEXT NOT NULL,
        received_at TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()

def log_click(telegram_id: str):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO clicks (telegram_id, clicked_at) VALUES (?, ?)",
        (telegram_id, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

def is_duplicate_event(event_id: str) -> bool:
    if not event_id:
        return False

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM postbacks WHERE event_id = ?", (event_id,))
    row = cur.fetchone()
    conn.close()
    return row is not None

def save_postback(event_id: str, event_type: str, sub1: str):
    if not event_id:
        return

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO postbacks (event_id, event_type, sub1, received_at) VALUES (?, ?, ?, ?)",
        (event_id, event_type, sub1, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

# =========================
# TELEGRAM
# =========================

def send_message(chat_id: str, text: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    try:
        requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text
            },
            timeout=15
        )
    except Exception as e:
        print("Telegram send error:", e)

# =========================
# INSTANT REDIRECT
# =========================

@app.route("/go")
def go():
    telegram_id = request.args.get("tgid", "").strip()

    if not telegram_id:
        return "Missing Telegram ID", 400

    # save click
    log_click(telegram_id)

    # redirect instantly to 1win with sub1
    separator = "&" if "?" in AFFILIATE_LINK else "?"
    redirect_link = f"{AFFILIATE_LINK}{separator}sub1={telegram_id}"

    return redirect(redirect_link, code=302)

# =========================
# POSTBACK
# =========================

@app.route("/postback")
def postback():
    event = request.args.get("event", "").strip()
    sub1 = request.args.get("sub1", "").strip()
    secret = request.args.get("secret", "").strip()
    event_id = request.args.get("event_id", "").strip()

    # 1) secret protection
    if secret != POSTBACK_SECRET:
        return "invalid secret", 403

    # 2) basic validation
    if not event or not sub1:
        return "missing params", 400

    # 3) duplicate protection
    if event_id and is_duplicate_event(event_id):
        return "duplicate ignored", 200

    # save postback event
    save_postback(event_id, event, sub1)

    # 4) handle events
    if event == "registration":
        send_message(
            sub1,
            "Congratulations on successful registration! 🥳\n\n"
            "🌐 Step 2 - Make your first deposit.\n\n"
            "✦ The higher the deposit, the higher your LEVEL in the bot. "
            "Higher levels allow you to receive more signals with a higher probability of success.\n\n"
            "● After completing your first deposit, you will automatically receive a notification from the bot."
        )
        return "registration ok", 200

    if event == "first_deposit":
        send_message(
            sub1,
            "Your deposit has been successfully verified! Access to signals is now open."
        )
        return "deposit ok", 200

    return "unknown event", 400

# =========================
# OPTIONAL DEBUG ROUTES
# =========================

@app.route("/")
def home():
    return "Complix postback server is running."

@app.route("/debug/clicks")
def debug_clicks():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT telegram_id, clicked_at FROM clicks ORDER BY id DESC LIMIT 20")
    rows = cur.fetchall()
    conn.close()

    output = ["Recent clicks:"]
    for row in rows:
        output.append(f"telegram_id={row[0]} | clicked_at={row[1]}")
    return "<br>".join(output)

@app.route("/debug/postbacks")
def debug_postbacks():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT event_id, event_type, sub1, received_at FROM postbacks ORDER BY id DESC LIMIT 20")
    rows = cur.fetchall()
    conn.close()

    output = ["Recent postbacks:"]
    for row in rows:
        output.append(f"event_id={row[0]} | type={row[1]} | sub1={row[2]} | at={row[3]}")
    return "<br>".join(output)

# =========================
# START
# =========================

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
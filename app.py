#from flask import Flask, render_template, request, jsonify, Response
from flask import Flask, render_template, request, jsonify, Response, flash, redirect, url_for
from dotenv import load_dotenv
import os
import sqlite3
from pathlib import Path
from datetime import datetime
import re

# ---------- Config ----------
APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "kalixis.db"

load_dotenv()

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "change_this_secret_key"),
    DB_PATH=DB_PATH
)

# ---------- DB ----------
def get_db():
    conn = sqlite3.connect(app.config["DB_PATH"])
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        cur = conn.cursor()
        cur.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            ip TEXT
        )
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS chat_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_text TEXT NOT NULL,
            bot_text TEXT NOT NULL,
            created_at TEXT NOT NULL,
            ip TEXT,
            state TEXT
        )
        """)
        conn.commit()

init_db()

# ---------- Routes ----------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/services")
def services():
    return render_template("services.html")

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()
        ip = request.headers.get("X-Forwarded-For", request.remote_addr)

        if not name or not email or not message:
            flash("All fields are required.", "danger")
            return redirect(url_for("contact"))
        if len(message) < 5:
            flash("Message too short.", "danger")
            return redirect(url_for("contact"))
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            flash("Invalid email address.", "danger")
            return redirect(url_for("contact"))

        with get_db() as conn:
            conn.execute(
                "INSERT INTO contacts (name, email, message, created_at, ip) VALUES (?, ?, ?, ?, ?)",
                (name, email, message, datetime.utcnow().isoformat(), ip)
            )
            conn.commit()

        flash("Your message has been sent successfully!", "success")
        return redirect(url_for("contact"))

    return render_template("contact.html")

@app.route("/chatbot")
def chatbot():
    return render_template("chatbot.html")

# ---------- Chatbot ----------
@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    user_text = (data.get("message") or "").strip()
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)

    if not user_text:
        return jsonify({"ok": False, "reply": "Please enter a message."}), 400

    conn = get_db()
    cur = conn.cursor()

    # Get last state
    cur.execute("SELECT state FROM chat_logs WHERE ip=? ORDER BY id DESC LIMIT 1", (ip,))
    row = cur.fetchone()
    last_state = row["state"] if row else "intro"

    reply, new_state = None, last_state
    lower = user_text.lower()

    # Flow logic
    if last_state == "intro":
        reply = (
            "Welcome to Kalixis. We help with:\n"
            "- Web Development\n"
            "- Data Analytics & Machine Learning\n"
            "- Business Strategy & Consulting\n\n"
            "Which area interests you?"
        )
        new_state = "education"

    elif last_state == "education":
        if any(k in lower for k in ["web", "site", "frontend", "backend"]):
            reply = (
                "We build modern websites:\n"
                "- Secure and scalable\n"
                "- Built with Flask, Django, and React\n"
                "- Optimized for speed and SEO\n\n"
                "Would you like to connect with our team?"
            )
            new_state = "qualification"

        elif any(k in lower for k in ["data", "ml", "ai", "analytics"]):
            reply = (
                "We deliver data solutions:\n"
                "- Interactive analytics dashboards\n"
                "- Machine Learning models for predictions\n"
                "- Data audits and pipeline setup\n\n"
                "Would you like to connect with our team?"
            )
            new_state = "qualification"

        elif any(k in lower for k in ["business", "strategy", "consulting"]):
            reply = (
                "We support business growth:\n"
                "- Digital strategy consulting\n"
                "- Process automation\n"
                "- Technology roadmaps\n\n"
                "Would you like to connect with our team?"
            )
            new_state = "qualification"

        else:
            reply = (
                "I didn’t catch that. Please choose:\n"
                "- Web Development\n"
                "- Data/ML\n"
                "- Business Consulting"
            )
            new_state = "education"

    elif last_state == "qualification":
        if any(k in lower for k in ["yes", "sure", "ok", "connect", "contact"]):
            reply = "Great! Please use our contact form at /contact or share your email here."
            new_state = "contact"

        elif any(k in lower for k in ["no", "later", "not"]):
            reply = (
                "No problem. I can explain more about our services if you’d like.\n"
                "Would you like to hear about Web Development, Data/ML, or Business Consulting?"
            )
            new_state = "education"

        elif any(k in lower for k in ["web", "site", "frontend", "backend"]):
            reply = (
                "Our web development covers:\n"
                "- Flask/Django backends\n"
                "- React frontends\n"
                "- Scalable hosting and deployment\n\n"
                "Would you like to connect with our team?"
            )
            new_state = "qualification"

        elif any(k in lower for k in ["data", "ml", "ai", "analytics"]):
            reply = (
                "Our data services include:\n"
                "- Machine Learning deployment\n"
                "- Dashboard design\n"
                "- Data pipeline automation\n\n"
                "Would you like to connect with our team?"
            )
            new_state = "qualification"

        elif any(k in lower for k in ["business", "strategy", "consulting"]):
            reply = (
                "Our consulting services provide:\n"
                "- Market research\n"
                "- Technology adoption plans\n"
                "- Digital transformation strategies\n\n"
                "Would you like to connect with our team?"
            )
            new_state = "qualification"

        else:
            reply = "Would you like to connect with our team? (yes/no)"
            new_state = "qualification"

    elif last_state == "contact":
        if "@" in user_text and "." in user_text:  # crude email check
            reply = f"Thanks! We’ve noted your email: {user_text}. Our team will reach out soon."
            # Save also to contacts
            cur.execute(
                "INSERT INTO contacts (name, email, message, created_at, ip) VALUES (?, ?, ?, ?, ?)",
                ("Chatbot User", user_text, "Shared email via chatbot", datetime.utcnow().isoformat(), ip)
            )
            conn.commit()
            new_state = "done"
        else:
            reply = "Please use our contact form at /contact or share your email here."
            new_state = "contact"

    else:
        reply = (
            "Thanks for chatting with Kalixis.\n"
            "Would you like to learn more about Web Development, Data/ML, or Business Consulting?"
        )
        new_state = "education"

    # Save log
    cur.execute(
        "INSERT INTO chat_logs (user_text, bot_text, created_at, ip, state) VALUES (?, ?, ?, ?, ?)",
        (user_text, reply, datetime.utcnow().isoformat(), ip, new_state)
    )
    conn.commit()
    conn.close()

    return jsonify({"ok": True, "reply": reply})

# ---------- Admin ----------
@app.route("/admin/chats/export")
def export_chats_csv():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM chat_logs ORDER BY created_at DESC")
    rows = cur.fetchall()
    conn.close()

    def generate():
        header = ["id", "user_text", "bot_text", "created_at", "ip"]
        yield ",".join(header) + "\n"
        for row in rows:
            yield f"{row['id']},{row['user_text'].replace(',', ' ')},{row['bot_text'].replace(',', ' ')},{row['created_at']},{row['ip']}\n"

    return Response(generate(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=chats.csv"})

@app.route("/admin/messages")
def admin_messages():
    conn = sqlite3.connect("kalixis.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM contacts ORDER BY created_at DESC")
    contacts = cur.fetchall()
    cur.execute("SELECT * FROM chat_logs ORDER BY created_at DESC LIMIT 50")
    chat_logs = cur.fetchall()
    conn.close()

    return render_template("admin_messages.html", contacts=contacts, chat_logs=chat_logs)

# ---------- Run ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

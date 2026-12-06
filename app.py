import os
import requests
import urllib.parse
from flask import Flask, render_template, request, redirect
import re
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

DATABASE_URL = os.environ.get("DATABASE_URL")
MY_PHONE = "254184503834"
MY_APIKEY = "6984955"
SITE_URL = "https://smart-loan.onrender.com"
CURRENCY = "P"

def get_db():
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id SERIAL PRIMARY KEY,
            full_name TEXT,
            phone TEXT,
            amount TEXT,
            income TEXT,
            purpose TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

init_db()

def send_whatsapp(to_phone, message):
    try:
        clean = re.sub(r"\D", "", str(to_phone))
        url = "https://api.callmebot.com/whatsapp.php"
        response = requests.get(url, params={"phone": clean, "text": message, "apikey": MY_APIKEY}, timeout=15)
        print("WhatsApp response:", response.status_code, response.text, flush=True)
        return response.ok
    except Exception as e:
        print("WhatsApp sending failed:", e, flush=True)
        return False

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/apply", methods=["GET", "POST"])
def apply():
    if request.method == "POST":
        full_name = request.form.get("full_name")
        phone = request.form.get("phone")
        amount = request.form.get("amount")
        income = request.form.get("income")
        purpose = request.form.get("purpose")
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("INSERT INTO applications (full_name, phone, amount, income, purpose, status) VALUES (%s,%s,%s,%s,%s,'Pending')", (full_name, phone, amount, income, purpose))
            conn.commit()
            cur.close()
            conn.close()
        except Exception as e:
            print(f"DB save failed: {e}", flush=True)
        msg = f"NEW LOAN APPLICATION\nName: {full_name}\nPhone: {phone}\nAmount: {CURRENCY}{amount}\nIncome: {CURRENCY}{income}\nPurpose: {purpose}\nTap to approve: {SITE_URL}/admin"
        send_whatsapp(MY_PHONE, msg)
        return redirect("/success")
    return render_template("apply.html")

@app.route("/requirements")
def requirements():
    return render_template("requirements.html")

@app.route("/admin")
def admin():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM applications ORDER BY id DESC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("admin.html", applications=rows)

@app.route("/admin/approve/<int:app_id>", methods=["POST"])
def approve(app_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE applications SET status='Approved' WHERE id=%s", (app_id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/admin")

@app.route("/admin/decline/<int:app_id>", methods=["POST"])
def decline(app_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE applications SET status='Declined' WHERE id=%s", (app_id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect("/admin")

@app.route("/success")
def success():
    return render_template("success.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template_string

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "operations.db"
DB_PATH.parent.mkdir(exist_ok=True, parents=True)
WHATSAPP_DB = Path("C:/Users/anujq/OneDrive/Documents/project_pound/bashit_whatsapp_leads/data/leads.db")
WHATSAPP_API = "http://localhost:5000/api/leads"

app = Flask(__name__)

CAPTAINS = {
    1: {"name": "Sanjay Nair", "region": "Whitefield"},
    2: {"name": "Meera Singh", "region": "Hoodi"},
    3: {"name": "Rohit Das", "region": "Kadugodi"},
}
VENDOR_CATEGORIES = {
    "cake": "Cake Studio",
    "food": "Catering Hub",
    "decoration": "Decor House",
    "photography": "LensCraft",
    "music": "SoundWave",
    "venue": "Venue Partners",
}


def get_db_connection():
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS lead_records (
                id INTEGER PRIMARY KEY,
                customer_name TEXT,
                phone TEXT,
                email TEXT,
                event_type TEXT,
                guest_count INTEGER,
                city TEXT,
                event_date TEXT,
                budget TEXT,
                status TEXT,
                quote_json TEXT,
                created_at TEXT,
                updated_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS captain_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_id INTEGER,
                captain_id INTEGER,
                captain_name TEXT,
                region TEXT,
                status TEXT DEFAULT 'assigned',
                assigned_at TEXT,
                note TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vendor_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_id INTEGER,
                category TEXT,
                vendor_name TEXT,
                vendor_phone TEXT,
                order_details TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT,
                updated_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sync_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT,
                lead_id INTEGER,
                action TEXT,
                synced_at TEXT
            )
            """
        )


def normalize_lead_row(row):
    return {
        "id": row["id"],
        "customer_name": row["customer_name"],
        "phone": row["phone"],
        "email": row["email"],
        "event_type": row["event_type"],
        "guest_count": row["guest_count"],
        "city": row["city"],
        "event_date": row["event_date"],
        "budget": row["budget"],
        "status": row["status"],
        "quote_json": json.loads(row["quote_json"]) if row["quote_json"] else None,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def fetch_whatsapp_leads():
    if WHATSAPP_DB.exists():
        conn = sqlite3.connect(WHATSAPP_DB)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM leads ORDER BY created_at DESC LIMIT 50"
        ).fetchall()
        conn.close()
        return [
            {
                "id": r["id"],
                "customer_name": r["name"],
                "phone": r["phone"],
                "email": r["email"] or "",
                "event_type": r["event_type"],
                "guest_count": r["guest_count"],
                "city": r["city"],
                "event_date": r["event_date"],
                "budget": r["budget"],
                "status": r["status"],
                "quote_json": json.loads(r["quote_json"]) if r["quote_json"] else None,
                "created_at": r["created_at"],
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]
    try:
        response = requests.get(WHATSAPP_API, timeout=10)
        if response.ok:
            return response.json().get("leads", [])
    except Exception:
        pass
    return []


def assign_captain(lead_id, lead_data):
    region = (lead_data.get("city") or "Whitefield").strip() or "Whitefield"
    captain_id = 1
    if "hoodi" in region.lower():
        captain_id = 2
    elif "kadugodi" in region.lower() or "varthur" in region.lower():
        captain_id = 3
    captain = CAPTAINS.get(captain_id, CAPTAINS[1])
    with get_db_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM captain_assignments WHERE lead_id = ?", (lead_id,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE captain_assignments SET captain_id = ?, captain_name = ?, region = ?, status = 'assigned', assigned_at = ? WHERE lead_id = ?",
                (captain_id, captain["name"], region, datetime.utcnow().isoformat(), lead_id),
            )
        else:
            conn.execute(
                "INSERT INTO captain_assignments (lead_id, captain_id, captain_name, region, status, assigned_at, note) VALUES (?, ?, ?, ?, 'assigned', ?, 'Automated captain assignment from lead sync')",
                (lead_id, captain_id, captain["name"], region, datetime.utcnow().isoformat()),
            )
    return captain


def create_vendor_orders(lead_id, lead_data):
    categories = ["cake", "food", "decoration", "photography", "music", "venue"]
    sample_phone = {
        "cake": "+91 90000 11111",
        "food": "+91 90000 22222",
        "decoration": "+91 90000 33333",
        "photography": "+91 90000 44444",
        "music": "+91 90000 55555",
        "venue": "+91 90000 66666",
    }
    with get_db_connection() as conn:
        for category in categories:
            if not conn.execute(
                "SELECT 1 FROM vendor_orders WHERE lead_id = ? AND category = ? LIMIT 1",
                (lead_id, category),
            ).fetchone():
                conn.execute(
                    "INSERT INTO vendor_orders (lead_id, category, vendor_name, vendor_phone, order_details, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)",
                    (
                        lead_id,
                        category,
                        VENDOR_CATEGORIES.get(category, "Vendor"),
                        sample_phone.get(category, "+91 90000 00000"),
                        json.dumps({
                            "lead_id": lead_id,
                            "event_type": lead_data.get("event_type"),
                            "event_date": lead_data.get("event_date"),
                            "city": lead_data.get("city"),
                            "budget": lead_data.get("budget"),
                            "note": f"Order for {category} service"
                        }),
                        datetime.utcnow().isoformat(),
                        datetime.utcnow().isoformat(),
                    ),
                )


def sync_leads():
    leads = fetch_whatsapp_leads()
    with get_db_connection() as conn:
        for lead in leads:
            lead_id = lead.get("id")
            conn.execute(
                """
                INSERT OR REPLACE INTO lead_records (
                    id, customer_name, phone, email, event_type, guest_count, city, event_date,
                    budget, status, quote_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lead_id,
                    lead.get("customer_name") or lead.get("name") or "Customer",
                    lead.get("phone") or "",
                    lead.get("email") or "",
                    lead.get("event_type") or "Birthday",
                    lead.get("guest_count") or 0,
                    lead.get("city") or "",
                    lead.get("event_date") or "",
                    lead.get("budget") or "0",
                    lead.get("status") or "new",
                    json.dumps(lead.get("quote_json") or {}, default=str),
                    lead.get("created_at") or datetime.utcnow().isoformat(),
                    lead.get("updated_at") or datetime.utcnow().isoformat(),
                ),
            )
            conn.execute(
                "INSERT INTO sync_logs (source, lead_id, action, synced_at) VALUES (?, ?, 'synced', ?)",
                ("whatsapp", lead_id, datetime.utcnow().isoformat()),
            )
    for lead in leads:
        lead_id = lead.get("id")
        assign_captain(lead_id, lead)
        create_vendor_orders(lead_id, lead)
    return len(leads)


@app.route("/")
def dashboard():
    sync_leads()
    with get_db_connection() as conn:
        leads = conn.execute(
            "SELECT * FROM lead_records ORDER BY updated_at DESC LIMIT 25"
        ).fetchall()
        assignments = conn.execute(
            "SELECT * FROM captain_assignments ORDER BY assigned_at DESC"
        ).fetchall()
        orders = conn.execute(
            "SELECT * FROM vendor_orders ORDER BY created_at DESC LIMIT 25"
        ).fetchall()
    return render_template_string(
        '''
        <html><head><title>BashIt Operations</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 25px; background: #f6f7fb; }
            .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
            .box { background: white; border-radius: 12px; padding: 18px; box-shadow: 0 8px 28px rgba(0,0,0,0.05); }
            table { border-collapse: collapse; width: 100%; }
            th, td { border-bottom: 1px solid #e5e7eb; padding: 8px; text-align: left; font-size: 12px; }
            h2 { margin-top: 0; }
        </style></head><body>
        <h1>BashIt Operations Board</h1>
        <div class="grid">
            <div class="box">
                <h2>Recent Leads</h2>
                <table>
                    <tr><th>ID</th><th>Customer</th><th>Event</th><th>City</th><th>Status</th></tr>
                    {% for lead in leads %}
                    <tr><td>{{ lead['id'] }}</td><td>{{ lead['customer_name'] }}</td><td>{{ lead['event_type'] }}</td><td>{{ lead['city'] }}</td><td>{{ lead['status'] }}</td></tr>
                    {% endfor %}
                </table>
            </div>
            <div class="box">
                <h2>Captain Assignments</h2>
                <table>
                    <tr><th>Lead</th><th>Captain</th><th>Region</th><th>Status</th></tr>
                    {% for a in assignments %}
                    <tr><td>{{ a['lead_id'] }}</td><td>{{ a['captain_name'] }}</td><td>{{ a['region'] }}</td><td>{{ a['status'] }}</td></tr>
                    {% endfor %}
                </table>
            </div>
        </div>
        <div class="box" style="margin-top:20px;">
            <h2>Vendor Orders</h2>
            <table>
                <tr><th>Lead</th><th>Category</th><th>Vendor</th><th>Status</th></tr>
                {% for o in orders %}
                <tr><td>{{ o['lead_id'] }}</td><td>{{ o['category'] }}</td><td>{{ o['vendor_name'] }}</td><td>{{ o['status'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
        </body></html>
        ''',
        leads=leads,
        assignments=assignments,
        orders=orders,
    )


@app.route("/api/leads")
def api_leads():
    sync_leads()
    with get_db_connection() as conn:
        leads = conn.execute("SELECT * FROM lead_records ORDER BY updated_at DESC LIMIT 25").fetchall()
    return jsonify({"count": len(leads), "leads": [normalize_lead_row(l) for l in leads]})


@app.route("/api/assignments")
def api_assignments():
    with get_db_connection() as conn:
        assignments = conn.execute("SELECT * FROM captain_assignments ORDER BY assigned_at DESC").fetchall()
        orders = conn.execute("SELECT * FROM vendor_orders ORDER BY created_at DESC").fetchall()
    return jsonify({
        "assignments": [
            {
                "id": row["id"],
                "lead_id": row["lead_id"],
                "captain_id": row["captain_id"],
                "captain_name": row["captain_name"],
                "region": row["region"],
                "status": row["status"],
                "assigned_at": row["assigned_at"],
            }
            for row in assignments
        ],
        "vendor_orders": [
            {
                "id": row["id"],
                "lead_id": row["lead_id"],
                "category": row["category"],
                "vendor_name": row["vendor_name"],
                "vendor_phone": row["vendor_phone"],
                "status": row["status"],
                "order_details": json.loads(row["order_details"]) if row["order_details"] else {},
            }
            for row in orders
        ],
    })


@app.route("/health")
def health():
    return {"status": "ok", "db": str(DB_PATH)}, 200


init_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8001, debug=True)

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, redirect, render_template_string, request, session, url_for

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "operations.db"
APP_SECRET = "bashit-operations-admin-secret"

app = Flask(__name__)
app.secret_key = APP_SECRET

ADMIN_USERS = {
    "admin": {"password": "bashitadmin123"},
}


def get_db_connection():
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_admin_user():
    with get_db_connection() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS admin_users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT)"
        )
        conn.execute(
            "INSERT OR IGNORE INTO admin_users (username, password) VALUES (?, ?)",
            ("admin", "bashitadmin123"),
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS managed_users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, role TEXT, name TEXT, phone TEXT, created_at TEXT)"
        )
        seed_users = [
            ("captain1", "bashit123", "captain", "Sanjay Nair", "+91 90000 12345"),
            ("captain2", "bashit123", "captain", "Meera Singh", "+91 90001 12345"),
            ("captain3", "bashit123", "captain", "Rohit Das", "+91 90002 12345"),
            ("cakevendor", "vendor123", "vendor", "Cake Studio", "+91 90003 12345"),
            ("foodvendor", "vendor123", "vendor", "Catering Hub", "+91 90004 12345"),
            ("decorvendor", "vendor123", "vendor", "Decor House", "+91 90005 12345"),
        ]
        for username, password, role, name, phone in seed_users:
            conn.execute(
                "INSERT OR IGNORE INTO managed_users (username, password, role, name, phone, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (username, password, role, name, phone, datetime.utcnow().isoformat()),
            )


def render_login(message=""):
    return render_template_string(
        '''
        <html><head><title>BashIt Admin Login</title>
        <style>body{font-family:Arial,sans-serif;background:#f4f6fb;display:flex;justify-content:center;align-items:center;height:100vh;} .card{background:white;padding:30px;border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,0.08);width:360px;} input{width:100%;padding:12px;margin:8px 0;border:1px solid #dbe2ef;border-radius:10px;} button{width:100%;padding:12px;border:none;background:#111827;color:white;border-radius:10px;font-weight:bold;} .msg{color:#b91c1c;margin-bottom:14px;}</style></head><body>
        <div class="card">
            <h2>BashIt Admin</h2>
            {% if message %}<div class="msg">{{ message }}</div>{% endif %}
            <form method="post">
                <input name="username" placeholder="Username" required>
                <input name="password" type="password" placeholder="Password" required>
                <button type="submit">Login</button>
            </form>
        </div>
        </body></html>
        ''',
        message=message,
    )


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if ADMIN_USERS.get(username, {}).get("password") == password:
            session["admin"] = username
            return redirect(url_for("admin_dashboard"))
        return render_login("Invalid username or password.")
    return render_login()


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect(url_for("admin_login"))


@app.route("/admin")
def admin_dashboard():
    if "admin" not in session:
        return redirect(url_for("admin_login"))
    with get_db_connection() as conn:
        leads = conn.execute("SELECT * FROM lead_records ORDER BY updated_at DESC LIMIT 20").fetchall()
        assignments = conn.execute("SELECT * FROM captain_assignments ORDER BY assigned_at DESC LIMIT 20").fetchall()
        orders = conn.execute("SELECT * FROM vendor_orders ORDER BY created_at DESC LIMIT 25").fetchall()
        users = conn.execute("SELECT * FROM managed_users ORDER BY created_at DESC").fetchall()
    return render_template_string(
        '''
        <html><head><title>BashIt Admin Dashboard</title>
        <style>body{font-family:Arial,sans-serif;background:#f5f7fb;margin:0;padding:24px;} .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;} .nav a{margin-right:12px; text-decoration:none; color:#0f766e; font-weight:bold;} .box{background:white;padding:18px;border-radius:12px;box-shadow:0 8px 28px rgba(0,0,0,0.04);margin-bottom:18px;} table{border-collapse:collapse;width:100%;} th,td{border-bottom:1px solid #e7ebf3;padding:10px;text-align:left;} a.button{display:inline-block;padding:10px 16px;background:#111827;color:white;border-radius:10px;text-decoration:none;} .chip{display:inline-block;background:#ecfeff;color:#0f766e;padding:6px 10px;border-radius:999px;font-size:12px;font-weight:bold;} </style></head><body>
        <div class="top">
            <h1>Operations Admin</h1>
            <div class="nav">
                <a href="/admin/users">Manage Users</a>
                <a class="button" href="/admin/logout">Logout</a>
            </div>
        </div>
        <div class="box">
            <h2>Lead Overview</h2>
            <table>
                <tr><th>ID</th><th>Customer</th><th>Event</th><th>City</th><th>Budget</th><th>Status</th></tr>
                {% for lead in leads %}
                <tr><td>{{ lead['id'] }}</td><td>{{ lead['customer_name'] }}</td><td>{{ lead['event_type'] }}</td><td>{{ lead['city'] }}</td><td>{{ lead['budget'] }}</td><td><span class="chip">{{ lead['status'] }}</span></td></tr>
                {% endfor %}
            </table>
        </div>
        <div class="box">
            <h2>Captains</h2>
            <table>
                <tr><th>Lead</th><th>Captain</th><th>Region</th><th>Status</th></tr>
                {% for row in assignments %}
                <tr><td>{{ row['lead_id'] }}</td><td>{{ row['captain_name'] }}</td><td>{{ row['region'] }}</td><td>{{ row['status'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
        <div class="box">
            <h2>Vendor Orders</h2>
            <table>
                <tr><th>Lead</th><th>Category</th><th>Vendor</th><th>Status</th></tr>
                {% for order in orders %}
                <tr><td>{{ order['lead_id'] }}</td><td>{{ order['category'] }}</td><td>{{ order['vendor_name'] }}</td><td>{{ order['status'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
        <div class="box">
            <h2>Managed Users</h2>
            <table>
                <tr><th>Username</th><th>Name</th><th>Role</th><th>Phone</th></tr>
                {% for user in users %}
                <tr><td>{{ user['username'] }}</td><td>{{ user['name'] }}</td><td>{{ user['role'] }}</td><td>{{ user['phone'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
        </body></html>
        ''',
        leads=leads,
        assignments=assignments,
        orders=orders,
        users=users,
    )


@app.route("/admin/users", methods=["GET", "POST"])
def admin_users():
    if "admin" not in session:
        return redirect(url_for("admin_login"))
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = (request.form.get("password") or "").strip()
        role = (request.form.get("role") or "vendor").strip()
        name = (request.form.get("name") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        if username and password:
            with get_db_connection() as conn:
                conn.execute(
                    "INSERT OR IGNORE INTO managed_users (username, password, role, name, phone, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (username, password, role, name or username, phone or "", datetime.utcnow().isoformat()),
                )
    with get_db_connection() as conn:
        users = conn.execute("SELECT * FROM managed_users ORDER BY created_at DESC").fetchall()
    return render_template_string(
        '''
        <html><head><title>Manage BashIt Users</title>
        <style>body{font-family:Arial,sans-serif;background:#f5f7fb;margin:0;padding:24px;} .top{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px;} .nav a{text-decoration:none;color:#0f766e;font-weight:bold;margin-right:12px;} .box{background:white;padding:18px;border-radius:12px;box-shadow:0 8px 28px rgba(0,0,0,0.04);margin-bottom:18px;} table{border-collapse:collapse;width:100%;} th,td{border-bottom:1px solid #e7ebf3;padding:10px;text-align:left;} input,select,button{width:100%;padding:12px;border-radius:10px;border:1px solid #dfe7f3;margin:8px 0;} button{background:#111827;color:white;border:none;font-weight:bold;} a.button{display:inline-block;padding:10px 16px;background:#111827;color:white;border-radius:10px;text-decoration:none;} </style></head><body>
        <div class="top">
            <h1>Manage Users</h1>
            <div class="nav">
                <a href="/admin">Dashboard</a>
                <a class="button" href="/admin/logout">Logout</a>
            </div>
        </div>
        <div class="box">
            <h2>Add New User</h2>
            <form method="post">
                <input name="username" placeholder="Username" required>
                <input name="password" type="password" placeholder="Password" required>
                <input name="name" placeholder="Name">
                <input name="phone" placeholder="Phone">
                <select name="role">
                    <option value="captain">Captain</option>
                    <option value="vendor">Vendor</option>
                    <option value="admin">Admin</option>
                </select>
                <button type="submit">Create User</button>
            </form>
        </div>
        <div class="box">
            <h2>Current Users</h2>
            <table>
                <tr><th>Username</th><th>Name</th><th>Role</th><th>Phone</th></tr>
                {% for user in users %}
                <tr><td>{{ user['username'] }}</td><td>{{ user['name'] }}</td><td>{{ user['role'] }}</td><td>{{ user['phone'] }}</td></tr>
                {% endfor %}
            </table>
        </div>
        </body></html>
        ''',
        users=users,
    )


ensure_admin_user()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8004, debug=True)

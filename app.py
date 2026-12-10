"""PartyPup operations console. Authentication is Firebase; authorization is enforced by PartyPup API."""
from __future__ import annotations

import os
from pathlib import Path

import requests
from flask import Flask, Response, abort, jsonify, request, send_from_directory

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, static_folder="static", static_url_path="/static")


@app.get("/")
def index():
    return send_from_directory(ROOT / "static", "index.html")


@app.get("/config.json")
def config():
    project_id = os.environ.get("FIREBASE_PROJECT_ID", "").strip()
    api_key = os.environ.get("FIREBASE_API_KEY", "").strip()
    app_id = os.environ.get("FIREBASE_WEB_APP_ID", "").strip()
    sender_id = os.environ.get("FIREBASE_MESSAGING_SENDER_ID", "").strip()
    if not all((project_id, api_key, app_id, sender_id)):
        return jsonify({"error": "Set FIREBASE_PROJECT_ID, FIREBASE_API_KEY, FIREBASE_WEB_APP_ID, and FIREBASE_MESSAGING_SENDER_ID."}), 503
    return jsonify({
        "firebase": {
            "apiKey": api_key,
            "authDomain": os.environ.get("FIREBASE_AUTH_DOMAIN", f"{project_id}.firebaseapp.com"),
            "projectId": project_id,
            "appId": app_id,
            "messagingSenderId": sender_id,
        }
    })


@app.route("/api/<path:path>", methods=["GET", "POST"])
def api_proxy(path: str):
    # This is a same-origin transport proxy only. The backend validates the Firebase
    # bearer token and staff claim on every admin endpoint.
    if not path.startswith("v1/admin/vendors"):
        abort(404)
    authorization = request.headers.get("Authorization", "")
    if not authorization.startswith("Bearer "):
        return jsonify({"detail": "Firebase sign-in is required."}), 401
    backend = os.environ.get("PARTYPUP_API_URL", "http://127.0.0.1:8000").rstrip("/")
    try:
        upstream = requests.request(
            request.method,
            f"{backend}/api/{path}",
            params=request.args,
            data=request.get_data(),
            headers={
                "Authorization": authorization,
                "Content-Type": request.headers.get("Content-Type", "application/json"),
                "Idempotency-Key": request.headers.get("Idempotency-Key", ""),
            },
            timeout=(5, 30),
        )
    except requests.RequestException:
        return jsonify({"detail": "PartyPup backend is unavailable."}), 502
    return Response(
        upstream.content,
        status=upstream.status_code,
        content_type=upstream.headers.get("Content-Type", "application/json"),
    )


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8004")), debug=False)
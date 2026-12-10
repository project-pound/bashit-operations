"""Compatibility entry point for deployments that still invoke admin_app.py."""
from app import app

if __name__ == "__main__":
    import os
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8004")), debug=False)
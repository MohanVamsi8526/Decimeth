from pathlib import Path

from flask import request, send_from_directory
from werkzeug.exceptions import NotFound

from app import app
from database.extensions import db

DIST = Path(__file__).resolve().parent / "frontend" / "dist"

if not (DIST / "index.html").is_file():
    raise RuntimeError("Build the React frontend first.")

with app.app_context():
    db.create_all()

@app.before_request
def serve_react():

    if request.method not in {"GET", "HEAD"}:
        return None

    path = request.path

    if (
        path == "/api"
        or path.startswith("/api/")
        or path == "/health"
    ):
        return None

    if path == "/":
        return send_from_directory(DIST, "index.html")

    if request.url_rule is not None:
        return None

    try:
        return send_from_directory(DIST, path.lstrip("/"))

    except NotFound:
        if "." in path.rsplit("/", 1)[-1]:
            return None

        return send_from_directory(DIST, "index.html")

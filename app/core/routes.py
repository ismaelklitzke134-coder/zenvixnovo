from flask import Blueprint, jsonify, render_template

from app.search.routes import CATEGORY_ITEMS

core = Blueprint("core", __name__)


@core.get("/")
def index():
    return render_template("index.html", categories=CATEGORY_ITEMS)


@core.get("/health")
def health():
    return jsonify({"status": "ok"})

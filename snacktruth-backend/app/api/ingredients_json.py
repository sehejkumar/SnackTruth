from __future__ import annotations
import json, os, html
from flask import Blueprint, jsonify, request, current_app, abort

ingredients_api = Blueprint("ingredients_api", __name__)

DEFAULT_JSON_PATH = os.environ.get(
    "HARMFUL_INGREDIENTS_JSON",
    os.path.join(os.path.dirname(__file__), "..", "data", "harmfulIngredients.json"),
)

_cache = {"path": None, "mtime": None, "data": None}

def _load_json(json_path: str = DEFAULT_JSON_PATH):
    global _cache
    path = os.path.abspath(json_path)
    try:
        mtime = os.path.getmtime(path)
    except FileNotFoundError:
        current_app.logger.error(f"JSON file not found at {path}")
        abort(500, description="Ingredients data file missing")
    if _cache["data"] is None or _cache["path"] != path or _cache["mtime"] != mtime:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        data = []
        for item in raw:
            item = dict(item)
            item["name"] = html.unescape(item.get("name", "")).strip()
            item["cleanName"] = html.unescape(item.get("cleanName", "")).strip()
            for k in ("alternatives", "specificFoods", "brands"):
                if not isinstance(item.get(k), list):
                    item[k] = []
            media = item.get("media") or {}
            if not isinstance(media, dict):
                media = {}
            media.setdefault("map", None)
            media.setdefault("text", None)
            media.setdefault("image", None)
            item["media"] = media
            data.append(item)
        _cache = {"path": path, "mtime": mtime, "data": data}
    return _cache["data"]

def _paginate(items, page: int, per_page: int):
    start = (page - 1) * per_page
    end = start + per_page
    return items[start:end], len(items)

@ingredients_api.get("/api/ingredients")
def list_ingredients():
    data = _load_json()
    q = (request.args.get("q") or "").strip().lower()
    page = max(int(request.args.get("page", 1)), 1)
    per_page = min(max(int(request.args.get("per_page", 25)), 1), 200)
    if q:
        def match(it):
            fields = [it.get("name", ""), it.get("cleanName", ""), it.get("whyHarmful", "") or "", it.get("useCase", "") or ""]
            return any(q in (v or "").lower() for v in fields)
        filtered = [it for it in data if match(it)]
    else:
        filtered = data
    page_items, total = _paginate(filtered, page, per_page)
    return jsonify({"items": page_items, "page": page, "per_page": per_page, "total": total})

@ingredients_api.get("/api/ingredients/<int:item_id>")
def get_ingredient(item_id: int):
    data = _load_json()
    for it in data:
        if it.get("id") == item_id:
            return jsonify(it)
    abort(404, description="Ingredient not found")

@ingredients_api.get("/api/ingredients/by-name/<path:name>")
def get_ingredient_by_name(name: str):
    data = _load_json()
    key = html.unescape(name).strip().lower()
    for it in data:
        if it.get("cleanName", "").strip().lower() == key or it.get("name", "").strip().lower() == key:
            return jsonify(it)
    abort(404, description="Ingredient not found")

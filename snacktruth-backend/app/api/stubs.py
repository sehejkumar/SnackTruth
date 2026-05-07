from flask import Blueprint, jsonify, request
from .ingredients_json import _load_json, _paginate

stubs = Blueprint("stubs", __name__)

@stubs.get("/api/foods")
def foods_stub():
    data = _load_json()
    foods = []
    for it in data:
        for f in it.get("specificFoods", []):
            foods.append({"ingredientId": it["id"], "ingredient": it["cleanName"], "food": f})
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    items, total = _paginate(foods, page, per_page)
    return jsonify({"items": items, "total": total, "page": page, "per_page": per_page})

@stubs.get("/api/brands")
def brands_stub():
    data = _load_json()
    brands = []
    for it in data:
        for b in it.get("brands", []):
            brands.append({"ingredientId": it["id"], "ingredient": it["cleanName"], "brand": b})
    return jsonify({"items": brands, "total": len(brands)})

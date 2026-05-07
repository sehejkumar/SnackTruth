import requests
from app import create_app
from app.extensions import db
from app.models import Brand, Food, Ingredient, HarmfulIngredient
import os, json

def get_or_create(model, defaults=None, **kwargs):
    obj = model.query.filter_by(**kwargs).first()
    if obj:
        return obj, False
    params = {**kwargs, **(defaults or {})}
    obj = model(**params)
    db.session.add(obj)
    return obj, True

def normalized_ingredients(product):
    names = []
    if isinstance(product.get("ingredients"), list):
        for it in product["ingredients"]:
            n = (it.get("text") or it.get("id") or "").strip()
            if n:
                names.append(n)
    else:
        txt = (product.get("ingredients_text") or "").replace(",", "\n")
        for raw in txt.splitlines():
            n = raw.strip()
            if n:
                names.append(n)
    seen, out = set(), []
    for n in names:
        low = n.lower()
        if low not in seen:
            seen.add(low)
            out.append(n)
    return out[:40]

def run(page_size=24, search_q=None):
    try:
        repo_root = os.path.dirname(os.path.dirname(__file__))
        candidates = [
            os.path.join(repo_root, '..', 'snacktruth-app', 'public', 'harmfulIngredients.json'),
            os.path.join(repo_root, 'app', 'data', 'harmfulIngredients.json'),
        ]
        harmful_map = None
        for p in candidates:
            p = os.path.abspath(p)
            if os.path.exists(p):
                with open(p, 'r', encoding='utf-8') as f:
                    harmful_map = json.load(f)
                break
        if isinstance(harmful_map, list):
            for row in harmful_map:
                name = (row.get('cleanName') or row.get('name') or '').strip()
                if not name:
                    continue
                ing = Ingredient.query.filter(Ingredient.name.ilike(name)).first()
                if not ing:
                    ing = Ingredient(name=name)
                    db.session.add(ing)
                hi = HarmfulIngredient.query.filter_by(ingredient_id=ing.id).first()
                if not hi:
                    hi = HarmfulIngredient(
                        ingredient=ing,
                        category=row.get('whyHarmful'),
                        note=row.get('useCase'),
                        why_harmful=row.get('whyHarmful'),
                        use_case=row.get('useCase'),
                        overconsumption=row.get('overconsumption'),
                        where_produced=row.get('whereProduced'),
                        alternatives=row.get('alternatives'),
                        media=row.get('media'),
                        specific_foods=row.get('specificFoods'),
                        brands=row.get('brands'),
                    )
                    db.session.add(hi)
        db.session.commit()
    except Exception:
        db.session.rollback()
        pass
    params = {"action": "process", "json": 1, "page_size": page_size}
    if search_q:
        params["search_terms"] = search_q

    r = requests.get("https://world.openfoodfacts.org/cgi/search.pl", params=params, timeout=20)
    r.raise_for_status()
    products = r.json().get("products", [])

    created = 0
    for p in products:
        name = (p.get("product_name") or p.get("generic_name") or "").strip()
        brand_name = (p.get("brands") or "").split(",")[0].strip() or "Unknown"
        if not name:
            continue

        brand, _ = get_or_create(Brand, name=brand_name)
        food, new_food = get_or_create(Food, name=name, brand_id=brand.id)

        for ing_name in normalized_ingredients(p):
            ing, _ = get_or_create(Ingredient, name=ing_name)
            if ing not in food.ingredients:
                food.ingredients.append(ing)

        if new_food:
            created += 1

    db.session.commit()
    print(f"New foods: {created}, total foods: {Food.query.count()}")

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        run(page_size=24)

import os
import json
from typing import Any, Dict, List, Iterable

from app import create_app
from app.extensions import db
from app.models import Brand, Food, Ingredient, HarmfulIngredient


def _repo_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(here)


def _public_data_dir() -> str:
    return os.path.join(_repo_root(), "snacktruth-app", "public")


def _read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _normalize_ingredients_text(text: str) -> List[str]:
    if not text:
        return []
    simplified = text.replace(";", "\n").replace(",", "\n")
    names: List[str] = []
    for raw in simplified.splitlines():
        name = raw.strip()
        if name:
            names.append(name)
    seen, out = set(), []
    for name in names:
        low = name.lower()
        if low not in seen:
            seen.add(low)
            out.append(name)
    return out[:60]


def _ensure_brand(session, name: str) -> Brand | None:
    if not name:
        return None
    obj = Brand.query.filter(Brand.name.ilike(name)).first()
    if obj is None:
        obj = Brand(name=name)
        session.add(obj)
        session.flush()
    return obj


def _ensure_ingredient(session, name: str) -> Ingredient:
    obj = Ingredient.query.filter(Ingredient.name.ilike(name)).first()
    if obj is None:
        obj = Ingredient(name=name)
        session.add(obj)
        session.flush()
    return obj


def seed_brands(brands_path: str) -> int:
    data = _read_json(brands_path)
    count = 0
    for row in data:
        name = (row.get("name") or "").strip()
        if not name:
            continue
        existing = Brand.query.filter(Brand.name.ilike(name)).first()
        if existing is None:
            db.session.add(Brand(name=name))
            count += 1
    db.session.commit()
    return count


def _map_nutritional_value(nv: Dict[str, Any] | None) -> Dict[str, Any]:
    if not isinstance(nv, dict):
        return {}
    return {
        "energy_kcal": nv.get("energyKcal"),
        "fat_g": nv.get("fatG"),
        "carbohydrates_g": nv.get("carbohydratesG"),
        "proteins_g": nv.get("proteinsG"),
    }


def seed_foods(foods_path: str, batch_commit_every: int = 200) -> int:
    data = _read_json(foods_path)
    created = 0
    processed = 0
    for row in data:
        processed += 1
        name = (row.get("name") or "").strip()
        if not name:
            continue

        brand_name = (row.get("brand") or "").strip()
        brand_obj = _ensure_brand(db.session, brand_name) if brand_name else None

        food = Food.query.filter_by(name=name).first()
        if food is None:
            food = Food(name=name)
            db.session.add(food)
            created += 1

        food.average_price = None
        food.characteristics = []
        food.nutritional_value = _map_nutritional_value(row.get("nutritionalValue"))
        food.ingredients_text = row.get("ingredients")
        media = row.get("media") or {}
        food.media = {"photo": media.get("photo")}
        if brand_obj is not None:
            food.brand = brand_obj

        # link ingredients
        for ing_name in _normalize_ingredients_text(food.ingredients_text or ""):
            ing = _ensure_ingredient(db.session, ing_name)
            if ing not in food.ingredients:
                food.ingredients.append(ing)

        if processed % batch_commit_every == 0:
            db.session.commit()

    db.session.commit()
    return created


def seed_harmful(harmful_path: str, batch_commit_every: int = 400) -> int:
    data = _read_json(harmful_path)
    created = 0
    processed = 0
    for row in data:
        processed += 1
        base_name = (row.get("cleanName") or row.get("name") or "").strip()
        if not base_name:
            continue
        ing = _ensure_ingredient(db.session, base_name)

        existing = HarmfulIngredient.query.filter_by(ingredient_id=ing.id).first()
        if existing is None:
            existing = HarmfulIngredient(ingredient=ing)
            db.session.add(existing)
            created += 1

        # populate metadata
        existing.category = row.get("whyHarmful")
        existing.note = row.get("useCase")
        existing.why_harmful = row.get("whyHarmful")
        existing.use_case = row.get("useCase")
        existing.overconsumption = row.get("overconsumption")
        existing.where_produced = row.get("whereProduced")
        existing.alternatives = row.get("alternatives") or []
        existing.media = row.get("media") or {}
        existing.specific_foods = row.get("specificFoods") or []
        existing.brands = row.get("brands") or []

        if processed % batch_commit_every == 0:
            db.session.commit()

    db.session.commit()
    return created


def seed_db(reset: bool = False) -> None:
    app = create_app()
    with app.app_context():
        if reset:
            db.drop_all()
            db.create_all()

        data_dir = _public_data_dir()
        brands_path = os.path.join(data_dir, "brands.json")
        foods_path = os.path.join(data_dir, "foods.json")
        harmful_path = os.path.join(data_dir, "ingredients.json")

        print(f"Seeding from {data_dir}")
        b_new = seed_brands(brands_path)
        print(f"Brands: +{b_new}")
        f_new = seed_foods(foods_path)
        print(f"Foods: +{f_new}")
        h_new = seed_harmful(harmful_path)
        print(f"HarmfulIngredient: +{h_new}")


if __name__ == "__main__":
    reset_flag = os.getenv("SEED_RESET", "0") in {"1", "true", "TRUE", "yes"}
    print(f"Reset flag: {reset_flag}")
    seed_db(reset=reset_flag)


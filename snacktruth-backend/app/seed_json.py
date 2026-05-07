from __future__ import annotations

import json, re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from flask import current_app
from app import create_app
from app.models import db, Brand, Ingredient, Food
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError

BATCH = 2000

def jload(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def as_rows(obj: Any, *, fallback_keys: Tuple[str, ...]) -> List[Dict[str, Any]]:
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for k in fallback_keys:
            if k in obj and isinstance(obj[k], list):
                return obj[k]
    return []

def norm(s: str) -> str:
    s = s.casefold().strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"[\",.;:!?]", "", s)
    return s

def build_ing_lookup(
    ings: Iterable[Ingredient],
    extra_clean_names: Dict[int, Optional[str]] = None
) -> Dict[str, int]:
    by_name: Dict[str, int] = {}
    for ing in ings:
        by_name[norm(ing.name)] = ing.id
    if extra_clean_names:
        for iid, cname in extra_clean_names.items():
            if cname:
                by_name.setdefault(norm(cname), iid)
    return by_name

def parse_ingredient_string(s: str) -> List[str]:
    s = re.sub(r"\{[^}]*\}", "", s)
    raw_parts = re.split(r",|;", s)
    parts = [p.strip() for p in raw_parts if p and p.strip()]
    tokens: List[str] = []
    for p in parts:
        p = re.sub(r"^contains\s+less\s+than\s+\d+%(\s+of)?\s+", "", p, flags=re.I)
        p = re.sub(r"^and/or\s+", "", p, flags=re.I)
        p = re.sub(r"\s+and/or\s+", " / ", p, flags=re.I)
        if p.upper() in {"AN EMULSIFIER", "COLOR", "COATING", "FLAVOR", "FLAVORED COATING"}:
            continue
        p = re.sub(r"\b(color|colour|flavor|flavour|emulsifier)\b$", "", p, flags=re.I).strip()
        if p:
            tokens.append(p)
    return tokens

def stmt_excluded(model, col):
    return pg_insert(model.__table__).excluded.__getattr__(col)

def upsert_ingredients(ing_rows: List[Dict[str, Any]]) -> Tuple[int, Dict[int, Optional[str]], List[str]]:
    warnings: List[str] = []
    rows = []
    clean_map: Dict[int, Optional[str]] = {}
    for r in ing_rows:
        iid = r.get("id")
        name = r.get("name") or r.get("cleanName")
        if iid is None or not name:
            warnings.append(f"Ingredient missing id/name: {r}")
            continue
        rows.append({"id": iid, "name": str(name).strip()})
        clean_map[iid] = r.get("cleanName")
    for i in range(0, len(rows), BATCH):
        chunk = rows[i:i+BATCH]
        stmt = pg_insert(Ingredient.__table__).values(chunk).on_conflict_do_update(
            index_elements=[Ingredient.id],
            set_={"name": stmt_excluded(Ingredient, "name")}
        )
        db.session.execute(stmt)
    db.session.flush()
    return len(rows), clean_map, warnings

def upsert_brands(brands_rows: List[Dict[str, Any]], ing_lookup: Dict[str, int]) -> Tuple[int, List[str]]:
    warnings: List[str] = []
    brand_rows = []
    for r in brands_rows:
        bid = r.get("id")
        name = r.get("name")
        if bid is None or not name:
            warnings.append(f"Brand missing id/name: {r}")
            continue
        brand_rows.append({"id": bid, "name": str(name).strip()})
    for i in range(0, len(brand_rows), BATCH):
        chunk = brand_rows[i:i+BATCH]
        stmt = pg_insert(Brand.__table__).values(chunk).on_conflict_do_update(
            index_elements=[Brand.id],
            set_={"name": stmt_excluded(Brand, "name")}
        )
        db.session.execute(stmt)
    db.session.flush()
    assoc_table = Brand.ingredients.property.secondary
    assoc_rows = []
    for r in brands_rows:
        bid = r.get("id")
        if bid is None:
            continue
        for ing_name in (r.get("harmfulIngredients") or []):
            key = norm(str(ing_name))
            iid = ing_lookup.get(key)
            if iid:
                assoc_rows.append({"brand_id": bid, "ingredient_id": iid})
            else:
                warnings.append(f"[brand:{r.get('name')}] could not match harmful ingredient: {ing_name!r}")
    for i in range(0, len(assoc_rows), 10000):
        chunk = assoc_rows[i:i+10000]
        if not chunk:
            continue
        stmt = pg_insert(assoc_table).values(chunk).on_conflict_do_nothing(
            index_elements=["brand_id", "ingredient_id"]
        )
        db.session.execute(stmt)
    db.session.flush()
    return len(brand_rows), warnings

def upsert_foods(food_rows: List[Dict[str, Any]], ing_lookup: Dict[str, int]) -> Tuple[int, List[str]]:
    warnings: List[str] = []
    existing_foods = db.session.execute(select(Food.id, Food.name)).all()
    existing_name_to_id = {norm(n): i for i, n in existing_foods}
    used_names: Dict[str, int] = dict(existing_name_to_id)
    brand_pairs = db.session.execute(select(Brand.id, Brand.name)).all()
    brand_map = {norm(n): i for i, n in brand_pairs}
    foods_values = []
    foods_tmp_brandname: List[Optional[str]] = []
    for r in food_rows:
        fid = r.get("id")
        name = r.get("name")
        if fid is None or not name:
            warnings.append(f"Food missing id/name: {r}")
            continue
        base_name = str(name).strip()
        key = norm(base_name)
        existing_owner = used_names.get(key)
        if existing_owner is not None and existing_owner != fid:
            cleaned_name = f"{base_name} [{fid}]"
            used_names[norm(cleaned_name)] = fid
        else:
            cleaned_name = base_name
            used_names[key] = fid
        bid = r.get("brand_id") or r.get("brandId")
        bname = r.get("brand") or r.get("brandName")
        if not bid and bname:
            bid = brand_map.get(norm(str(bname).strip()))
        foods_values.append({"id": fid, "name": cleaned_name, "brand_id": bid})
        foods_tmp_brandname.append(str(bname).strip() if bname else None)
    need_names = [bn for bn in foods_tmp_brandname if bn and norm(bn) not in brand_map]
    if need_names:
        dedup = list({norm(n): n for n in need_names}.values())
        rows = [{"name": n} for n in dedup]
        for i in range(0, len(rows), BATCH):
            chunk = rows[i:i+BATCH]
            stmt = pg_insert(Brand.__table__).values(chunk).on_conflict_do_nothing(index_elements=[Brand.name])
            db.session.execute(stmt)
        db.session.flush()
        new_pairs = db.session.execute(select(Brand.id, Brand.name).where(Brand.name.in_(dedup))).all()
        for i, n in new_pairs:
            brand_map[norm(n)] = i
        for idx, fv in enumerate(foods_values):
            if not fv["brand_id"]:
                bn = foods_tmp_brandname[idx]
                if bn:
                    fv["brand_id"] = brand_map.get(norm(bn))
    for i in range(0, len(foods_values), BATCH):
        chunk = foods_values[i:i+BATCH]
        stmt = pg_insert(Food.__table__).values(chunk).on_conflict_do_update(
            index_elements=[Food.id],
            set_={"name": stmt_excluded(Food, "name"), "brand_id": stmt_excluded(Food, "brand_id")}
        )
        db.session.execute(stmt)
    db.session.flush()
    assoc_table = Food.ingredients.property.secondary
    assoc_rows = []
    for r in food_rows:
        fid = r.get("id")
        if fid is None:
            continue
        ing_ids = r.get("ingredientIds") or r.get("ingredient_ids")
        if isinstance(ing_ids, list) and ing_ids:
            for iid in ing_ids:
                assoc_rows.append({"food_id": fid, "ingredient_id": iid})
        else:
            ing_field = r.get("ingredients") or r.get("ingredientString")
            if isinstance(ing_field, str) and ing_field.strip():
                tokens = parse_ingredient_string(ing_field)
                for t in tokens:
                    iid = ing_lookup.get(norm(t))
                    if not iid:
                        t_base = re.sub(r"\s*\([^)]*\)\s*", "", t).strip()
                        iid = ing_lookup.get(norm(t_base))
                    if iid:
                        assoc_rows.append({"food_id": fid, "ingredient_id": iid})
                    else:
                        warnings.append(f"[food:{r.get('name')}] unmatched token: {t!r}")
        for hn in (r.get("harmfulIngredients") or []):
            iid = ing_lookup.get(norm(str(hn)))
            if iid:
                assoc_rows.append({"food_id": fid, "ingredient_id": iid})
            else:
                warnings.append(f"[food:{r.get('name')}] harmful ingredient not found: {hn!r}")
    for i in range(0, len(assoc_rows), 10000):
        chunk = assoc_rows[i:i+10000]
        if not chunk:
            continue
        stmt = pg_insert(assoc_table).values(chunk).on_conflict_do_nothing(
            index_elements=["food_id", "ingredient_id"]
        )
        db.session.execute(stmt)
    db.session.flush()
    return len(foods_values), warnings

def bump_sequence(table: str, col: str) -> None:
    db.session.execute(text(f"""
        DO $$
        DECLARE v bigint;
        BEGIN
          SELECT MAX({col}) INTO v FROM {table};
          IF v IS NULL THEN
            PERFORM setval(pg_get_serial_sequence('{table}','{col}'), 1, false);
          ELSE
            PERFORM setval(pg_get_serial_sequence('{table}','{col}'), v, true);
          END IF;
        END$$;
    """))

def seed_from_dir(data_dir: Path) -> Dict[str, Any]:
    ing_path   = data_dir / "ingredients.json"
    brand_path = data_dir / "brands.json"
    food_path  = data_dir / "foods.json"
    print(f"[seed] data_dir: {data_dir}")
    print(f"[seed] exists: ingredients.json={ing_path.exists()} brands.json={brand_path.exists()} foods.json={food_path.exists()}")
    ing_raw   = jload(ing_path)   if ing_path.exists()   else []
    brand_raw = jload(brand_path) if brand_path.exists() else []
    food_raw  = jload(food_path)  if food_path.exists()  else []
    ing_rows   = as_rows(ing_raw,   fallback_keys=("ingredients", "data"))
    brand_rows = as_rows(brand_raw, fallback_keys=("brands", "data"))
    food_rows  = as_rows(food_raw,  fallback_keys=("foods", "data"))
    print(f"[seed] rows loaded: ingredients={len(ing_rows)} brands={len(brand_rows)} foods={len(food_rows)}")
    n_ings, clean_aliases, w_ing = upsert_ingredients(ing_rows)
    ing_lookup = build_ing_lookup(db.session.scalars(select(Ingredient)).all(), clean_aliases)
    n_brands, w_brand = upsert_brands(brand_rows, ing_lookup)
    db.session.flush()
    bump_sequence("brands", "id")
    ing_lookup = build_ing_lookup(db.session.scalars(select(Ingredient)).all(), clean_aliases)
    n_foods, w_food = upsert_foods(food_rows, ing_lookup)
    db.session.flush()
    bump_sequence("foods", "id")
    warnings = w_ing + w_brand + w_food
    return {"ingredients": n_ings, "brands": n_brands, "foods": n_foods, "warnings": warnings}

def main():
    app = create_app()
    with app.app_context():
        data_dir = Path(current_app.root_path).resolve() / "data"
        try:
            with db.session.begin():
                result = seed_from_dir(data_dir)
        except IntegrityError as e:
            db.session.rollback()
            print("Seeding failed with IntegrityError:", e)
            raise
        print(f"Seed complete: {result['ingredients']} ingredients, {result['brands']} brands, {result['foods']} foods.")
        if result["warnings"]:
            seen = set()
            for w in result["warnings"]:
                if w not in seen:
                    print(" -", w)
                    seen.add(w)

if __name__ == "__main__":
    main()

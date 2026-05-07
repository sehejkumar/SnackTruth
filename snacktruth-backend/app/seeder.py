import os
import json
from typing import Any, Dict, List, Set

from .extensions import db
from .models import Brand, Food, Ingredient, HarmfulIngredient

# Import enrich functions only when needed to avoid dependency issues
try:
    from .services.enrich import enrich_brand_images, enrich_ingredient_images, enrich_food_images
except ImportError:
    enrich_brand_images = enrich_ingredient_images = enrich_food_images = None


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


def _ensure_brand(session, name: str, meta: Dict[str, Any] | None = None) -> Brand | None:
    if not name:
        return None
    obj = Brand.query.filter(Brand.name.ilike(name)).first()
    if obj is None:
        obj = Brand(name=name)
        session.add(obj)
        session.flush()
    if meta:
        obj.founded = meta.get("founded")
        obj.headquarters = meta.get("headquarters")
        obj.parent_company = meta.get("parentCompany") or meta.get("parent_company")
        obj.products_sold = meta.get("productsSold") or []
        obj.description = meta.get("description")
        obj.media = meta.get("media") or {}
    return obj


def _ensure_ingredient(session, name: str) -> Ingredient:
    obj = Ingredient.query.filter(Ingredient.name.ilike(name)).first()
    if obj is None:
        obj = Ingredient(name=name)
        session.add(obj)
        session.flush()
    return obj


def _map_nutritional_value(nv: Dict[str, Any] | None) -> Dict[str, Any]:
    if not isinstance(nv, dict):
        return {}
    return {
        "energy_kcal": nv.get("energyKcal"),
        "fat_g": nv.get("fatG"),
        "saturated_fat_g": nv.get("saturatedFatG"),
        "trans_fat_g": nv.get("transFatG"),
        "cholesterol_mg": nv.get("cholesterolMg"),
        "sodium_mg": nv.get("sodiumMg"),
        "carbohydrates_g": nv.get("carbohydratesG"),
        "fiber_g": nv.get("fiberG"),
        "sugars_g": nv.get("sugarsG"),
        "proteins_g": nv.get("proteinsG"),
    }


def _read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def seed_brands(brands_path: str, logger=None) -> int:
    data = _read_json(brands_path)
    count = 0
    for row in data:
        name = (row.get("name") or "").strip()
        if not name:
            continue
        existing = Brand.query.filter(Brand.name.ilike(name)).first()
        if existing is None:
            existing = Brand(name=name)
            db.session.add(existing)
            count += 1
        # update metadata from JSON
        existing.founded = row.get("founded")
        existing.headquarters = row.get("headquarters")
        existing.parent_company = row.get("parentCompany")
        existing.products_sold = row.get("productsSold") or []
        existing.description = row.get("description")
        existing.media = row.get("media") or {}
        
        # Parse social links from individual fields into JSON object
        social_links = {}
        if row.get("social_twitter"):
            social_links["twitter"] = row.get("social_twitter")
        if row.get("social_instagram"):
            social_links["instagram"] = row.get("social_instagram")
        if row.get("social_facebook"):
            social_links["facebook"] = row.get("social_facebook")
        if row.get("social_tiktok"):
            social_links["tiktok"] = row.get("social_tiktok")
        if row.get("social_youtube"):
            social_links["youtube"] = row.get("social_youtube")
        existing.social_links = social_links if social_links else {}
    db.session.commit()
    
    if logger:
        logger.info(f"✓ Processed {len(data)} brands, created {count} new Brand records")
    
    return count


def seed_foods(
    foods_path: str,
    allowed_brand_names: Set[str] | None = None,
    allowed_ingredient_keys: Set[str] | None = None,
    batch_commit_every: int = 200,
    logger=None,
) -> int:
    data = _read_json(foods_path)

    # Group foods by normalized name (case-insensitive) to consolidate duplicates
    food_groups = {}
    for row in data:
        name = (row.get("name") or "").strip()
        if not name:
            continue

        normalized_name = name.lower()
        if normalized_name not in food_groups:
            food_groups[normalized_name] = {
                'name': name,  # Keep original casing from first occurrence
                'entries': []
            }
        food_groups[normalized_name]['entries'].append(row)

    created = 0
    processed = 0
    
    # Tracking for warnings
    missing_brands = set()
    missing_ingredients = set()

    for normalized_name, group_data in food_groups.items():
        processed += 1
        name = group_data['name']
        entries = group_data['entries']

        # Collect all brands from all entries (tracking first one for display)
        all_brand_names: Set[str] = set()
        primary_brand_name: str | None = None
        for entry in entries:
            brand_name = (entry.get("brand_name") or "").strip()
            if brand_name:
                all_brand_names.add(brand_name)
                if primary_brand_name is None:
                    primary_brand_name = brand_name

        # Collect all harmful ingredients from all entries (store both case variants)
        all_harmful_ingredients: Set[str] = set()
        harmful_name_list: List[str] = []
        seen_harmful_names: Set[str] = set()
        for entry in entries:
            harmful_ings = entry.get("harmful_ingredients", []) or []
            for ing in harmful_ings:
                original = (ing or "").strip()
                if not original:
                    continue
                lowered = original.lower()
                all_harmful_ingredients.add(lowered)
                if lowered not in seen_harmful_names:
                    seen_harmful_names.add(lowered)
                    harmful_name_list.append(original)
                # if(lowered =="tbhq (tert-butylhydroquinone)"):
                #     print(ing)
                #     # print(entry)
                #     print(name)
                #     # print(food_groups)
                #     print(normalized_name)

        # Aggregate basic metadata across duplicate entries
        upc_value = None
        category_value = None
        serving_size_value: Dict[str, Any] | None = None
        scores_value: Dict[str, Any] | None = None
        attribute_values: List[Any] = []
        seen_attributes: Set[str] = set()
        for entry in entries:
            if upc_value is None:
                upc_raw = (entry.get("upc") or "").strip()
                if upc_raw:
                    upc_value = upc_raw
            if category_value is None:
                category_raw = (entry.get("category") or "").strip()
                if category_raw:
                    category_value = category_raw
            if serving_size_value is None:
                serving_meta = entry.get("servingSize")
                if isinstance(serving_meta, dict):
                    serving_size_value = {
                        "text": serving_meta.get("text"),
                        "grams": serving_meta.get("grams"),
                        "unit": serving_meta.get("unit"),
                    }
            if scores_value is None:
                scores_meta = entry.get("scores")
                if isinstance(scores_meta, dict):
                    scores_value = scores_meta
            attrs = entry.get("foodAttributes")
            if attrs:
                if not isinstance(attrs, list):
                    attrs = [attrs]
                for attr in attrs:
                    key = json.dumps(attr, sort_keys=True, separators=(",", ":")) if isinstance(attr, (dict, list)) else str(attr)
                    if key not in seen_attributes:
                        seen_attributes.add(key)
                        attribute_values.append(attr)

        # Create consolidated food entry
        # Prepare display fields (defer creating Food until we know it qualifies)
        first_entry = entries[0]
        avg_price_value = None
        characteristics_value: List[Any] = []
        nutritional_value = _map_nutritional_value(first_entry.get("nutritionalValue"))
        initial_ingredients_text = first_entry.get("ingredients")  # Use first entry's ingredients text
        media_meta = first_entry.get("media") or {}
        media_value = {"photo": media_meta.get("photo")}
        youtube_video_id_value = first_entry.get("youtube_video_id")
        upc_final = upc_value
        category_final = category_value
        serving_size_final = serving_size_value
        food_attributes_value = attribute_values or None
        scores_final = scores_value

        # Build a union of all normalized ingredient names across duplicates (case-insensitive)
        all_ingredients_map: Dict[str, str] = {}  # lower_name -> first-seen original casing
        for entry in entries:
            entry_text = entry.get("ingredients") or ""
            for ing_name in _normalize_ingredients_text(entry_text):
                key = ing_name.strip().lower()
                if key and key not in all_ingredients_map:
                    all_ingredients_map[key] = ing_name.strip()

        # Build final ingredients_text using unique, first-seen casing
        ingredients_text_value = initial_ingredients_text
        if all_ingredients_map:
            ingredients_text_value = ", ".join(all_ingredients_map.values())

        # Resolve brand objects to link (respect allowed set)
        brand_objs: List[Brand] = []
        for brand_name in all_brand_names:
            if allowed_brand_names is None or brand_name.strip().lower() in allowed_brand_names:
                brand_obj = Brand.query.filter(Brand.name.ilike(brand_name)).first()
                if brand_obj:
                    brand_objs.append(brand_obj)
                else:
                    missing_brands.add(brand_name)

        # Resolve Ingredient objects to link (union of all ingredients plus harmful list), de-duplicated
        ingredient_objs: List[Ingredient] = []
        all_ingredient_keys: Set[str] = set(all_ingredients_map.keys())
        all_ingredient_keys.update(all_harmful_ingredients)
        if all_ingredient_keys:
            for key in sorted(all_ingredient_keys):
                if allowed_ingredient_keys is not None and key not in allowed_ingredient_keys:
                    continue
                # Prefer original casing if we have it; otherwise use the key
                display_name = all_ingredients_map.get(key, key)
                ing = Ingredient.query.filter(Ingredient.name.ilike(display_name)).first()
                if ing:
                    ingredient_objs.append(ing)
                else:
                    missing_ingredients.add(display_name)

        # Only create foods that have at least one brand OR at least one harmful ingredient
        qualifies = (len(brand_objs) > 0) or (len(harmful_name_list) > 0)
        if not qualifies:
            continue

        # Create consolidated food entry now that it qualifies
        food = Food(name=name)
        db.session.add(food)
        created += 1

        food.average_price = avg_price_value
        food.characteristics = characteristics_value
        food.nutritional_value = nutritional_value
        food.ingredients_text = ingredients_text_value
        food.media = media_value
        food.upc = upc_final
        food.category = category_final
        food.serving_size = serving_size_final
        food.food_attributes = food_attributes_value
        food.scores = scores_final
        food.harmful_ingredients = harmful_name_list or []
        food.youtube_video_id = youtube_video_id_value

        # Link brands
        for brand_obj in brand_objs:
            if brand_obj not in food.brands:
                food.brands.append(brand_obj)

        # Set primary brand to first one found (for backward compatibility)
        if food.brands:
            food.brand = food.brands[0]
        if food.brand:
            food.brand_name = food.brand.name
        elif primary_brand_name:
            food.brand_name = primary_brand_name
        else:
            food.brand_name = None

        # Link ingredients
        for ing in ingredient_objs:
            if ing not in food.ingredients:
                food.ingredients.append(ing)

        if processed % batch_commit_every == 0:
            db.session.commit()

    db.session.commit()
    
    # Log summary
    if logger:
        logger.info(f"✓ Created {created} foods from {len(food_groups)} unique names")
        if missing_brands:
            logger.warning(f"⚠ {len(missing_brands)} brand(s) referenced in foods not found in database (first 5): {list(missing_brands)[:5]}")
        if missing_ingredients:
            logger.warning(f"⚠ {len(missing_ingredients)} ingredient(s) referenced in foods not found in database (first 5): {list(missing_ingredients)[:5]}")
    
    return created


def seed_harmful(harmful_path: str, batch_commit_every: int = 400, logger=None) -> int:
    data = _read_json(harmful_path)
    created = 0
    processed = 0
    
    # Track referenced entities for validation after commit
    all_referenced_foods = set()
    all_referenced_brands = set()
    
    for row in data:
        processed += 1
        base_name = (row.get("name") or "").strip()
        if not base_name:
            continue
        # Ensure Ingredient exists (allowed list comes from JSON itself)
        ing = Ingredient.query.filter(Ingredient.name.ilike(base_name)).first()
        if ing is None:
            ing = Ingredient(name=base_name)
            db.session.add(ing)
            db.session.flush()
        # Use name directly; do not depend on cleanName from JSON
        ing.clean_name = base_name
        # Populate Ingredient fields directly from JSON (these are cached values from scraping)
        ing.why_harmful = row.get("whyHarmful")
        ing.use_case = row.get("useCase")
        ing.overconsumption = row.get("overconsumption")
        ing.where_produced = row.get("whereProduced")
        ing.alternatives = row.get("alternatives") or []
        ing.media = row.get("media") or {}
        ing.specific_foods = row.get("specificFoods") or []
        ing.brands_json = row.get("brands") or []
        ing.youtube_video_id = row.get("youtube_video_id")
        
        # Track referenced entities for logging
        for food_name in ing.specific_foods:
            if food_name:
                all_referenced_foods.add(food_name.strip().lower())
        for brand_name in ing.brands_json:
            if brand_name:
                all_referenced_brands.add(brand_name.strip().lower())

        existing = HarmfulIngredient.query.filter_by(ingredient_id=ing.id).first()
        if existing is None:
            existing = HarmfulIngredient(ingredient_id=ing.id)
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
        existing.youtube_video_id = row.get("youtube_video_id")

        if processed % batch_commit_every == 0:
            db.session.commit()

    db.session.commit()
    
    # Now validate referenced entities (after commit to avoid stale data errors)
    missing_foods = set()
    missing_brands = set()
    
    if all_referenced_foods:
        existing_food_names = {f.name.strip().lower() for f in Food.query.all()}
        missing_foods = all_referenced_foods - existing_food_names
    
    if all_referenced_brands:
        existing_brand_names = {b.name.strip().lower() for b in Brand.query.all()}
        missing_brands = all_referenced_brands - existing_brand_names
    
    # Log summary
    if logger:
        logger.info(f"✓ Processed {processed} harmful ingredients, created {created} new HarmfulIngredient records")
        if missing_foods:
            logger.warning(f"⚠ {len(missing_foods)} food(s) referenced in ingredient JSON not found in database (continuing) - first 5: {list(missing_foods)[:5]}")
        if missing_brands:
            logger.warning(f"⚠ {len(missing_brands)} brand(s) referenced in ingredient JSON not found in database (continuing) - first 5: {list(missing_brands)[:5]}")
    
    return created


def link_brand_ingredients_from_foods(logger=None) -> int:
    """
    Populate brand_ingredients association table by deriving relationships from foods.
    BLOCK A: If a food has brand X and ingredient Y, link brand X to ingredient Y.
    """
    from sqlalchemy.orm import selectinload
    from .models import brand_ingredients
    
    if logger:
        logger.info("📊 BLOCK A: Deriving brand-ingredient links from food relationships...")
    
    # Track unique (brand_id, ingredient_id) pairs to avoid duplicates
    seen_pairs = set()
    links_created = 0
    
    # Query all foods with their brands and ingredients preloaded
    foods = Food.query.options(
        selectinload(Food.brands),
        selectinload(Food.ingredients)
    ).all()
    
    if logger:
        logger.info(f"   Processing {len(foods)} foods to derive brand-ingredient relationships...")
    
    # Build the set of links to create
    for food in foods:
        for brand in food.brands:
            for ingredient in food.ingredients:
                pair = (brand.id, ingredient.id)
                if pair not in seen_pairs:
                    seen_pairs.add(pair)
    
    if logger:
        logger.info(f"   Found {len(seen_pairs)} unique brand-ingredient pairs to link")
    
    # Batch insert the links
    if seen_pairs:
        # Check which pairs already exist
        existing_pairs = set()
        existing_links = db.session.execute(
            db.select(brand_ingredients.c.brand_id, brand_ingredients.c.ingredient_id)
        ).fetchall()
        for brand_id, ingredient_id in existing_links:
            existing_pairs.add((brand_id, ingredient_id))
        
        # Insert only new pairs
        new_pairs = seen_pairs - existing_pairs
        if new_pairs:
            for i, (brand_id, ingredient_id) in enumerate(new_pairs):
                db.session.execute(
                    brand_ingredients.insert().values(
                        brand_id=brand_id,
                        ingredient_id=ingredient_id
                    )
                )
                links_created += 1
                
                # Batch commit every 500 links
                if (i + 1) % 500 == 0:
                    db.session.commit()
                    if logger:
                        logger.info(f"   ... committed {i + 1}/{len(new_pairs)} links")
            
            db.session.commit()
    
    if logger:
        logger.info(f"✓ BLOCK A: Created {links_created} new brand-ingredient links from foods")
    
    return links_created


def link_brand_ingredients_from_json(harmful_path: str, logger=None) -> int:
    """
    Populate brand_ingredients association table from scraped harmful ingredient JSON.
    BLOCK B: Use the 'brands' array from the harmful ingredients JSON.
    """
    from .models import brand_ingredients
    
    if logger:
        logger.info("📊 BLOCK B: Linking brand-ingredients from scraped harmful JSON...")
    
    data = _read_json(harmful_path)
    
    # Track unique (brand_id, ingredient_id) pairs
    seen_pairs = set()
    links_created = 0
    missing_brands = set()
    missing_ingredients = set()
    
    for row in data:
        base_name = (row.get("name") or "").strip()
        if not base_name:
            continue
        
        # Look up the ingredient
        ing = Ingredient.query.filter(Ingredient.name.ilike(base_name)).first()
        if not ing:
            missing_ingredients.add(base_name)
            continue
        
        # Get brands array from JSON
        brands_list = row.get("brands") or []
        for brand_name in brands_list:
            brand_name = (brand_name or "").strip()
            if not brand_name:
                continue
            
            # Look up the brand (case-insensitive)
            brand = Brand.query.filter(Brand.name.ilike(brand_name)).first()
            if not brand:
                missing_brands.add(brand_name)
                continue
            
            pair = (brand.id, ing.id)
            seen_pairs.add(pair)
    
    if logger:
        logger.info(f"   Found {len(seen_pairs)} unique brand-ingredient pairs from JSON")
        if missing_brands:
            logger.warning(f"   ⚠ {len(missing_brands)} brand(s) in JSON not found in database (first 5): {list(missing_brands)[:5]}")
        if missing_ingredients:
            logger.warning(f"   ⚠ {len(missing_ingredients)} ingredient(s) in JSON not found in database (first 5): {list(missing_ingredients)[:5]}")
    
    # Batch insert the links
    if seen_pairs:
        # Check which pairs already exist
        existing_pairs = set()
        existing_links = db.session.execute(
            db.select(brand_ingredients.c.brand_id, brand_ingredients.c.ingredient_id)
        ).fetchall()
        for brand_id, ingredient_id in existing_links:
            existing_pairs.add((brand_id, ingredient_id))
        
        # Insert only new pairs
        new_pairs = seen_pairs - existing_pairs
        if new_pairs:
            for i, (brand_id, ingredient_id) in enumerate(new_pairs):
                db.session.execute(
                    brand_ingredients.insert().values(
                        brand_id=brand_id,
                        ingredient_id=ingredient_id
                    )
                )
                links_created += 1
                
                # Batch commit every 500 links
                if (i + 1) % 500 == 0:
                    db.session.commit()
                    if logger:
                        logger.info(f"   ... committed {i + 1}/{len(new_pairs)} links")
            
            db.session.commit()
    
    if logger:
        logger.info(f"✓ BLOCK B: Created {links_created} new brand-ingredient links from JSON")
    
    return links_created


def _delete_all_rows_preserve_schema(logger=None) -> None:
    """Delete all rows from all tables while preserving schema."""
    engine = db.engine
    if logger:
        logger.info("Resetting database: deleting all rows (preserve tables)")

    # Clear out any existing unit-of-work state so we don't try to flush ORM
    # objects whose underlying rows are about to be removed directly.
    try:
        db.session.rollback()
    except Exception:
        pass
    db.session.remove()

    from sqlalchemy import text
    with engine.begin() as conn:
        # Disable FK checks for SQLite to avoid constraint issues during deletes
        backend = engine.url.get_backend_name()
        if backend == "sqlite":
            conn.execute(text("PRAGMA foreign_keys = OFF"))
        # Delete from child to parent order
        for table in reversed(db.metadata.sorted_tables):
            conn.execute(table.delete())
        if backend == "sqlite":
            conn.execute(text("PRAGMA foreign_keys = ON"))

    # Start subsequent seed work with a fresh scoped session.
    db.session.remove()


def seed_db(reset: bool = False, data_dir: str | None = None, logger=None) -> None:
    if data_dir is None:
        # repo_root/snacktruth-app/public
        app_dir = os.path.dirname(os.path.abspath(__file__))
        backend_root = os.path.dirname(app_dir)
        repo_root = os.path.dirname(backend_root)
        data_dir = os.path.join(repo_root, "snacktruth-app", "public")

    brands_path = os.path.join(data_dir, "brands.json")
    foods_path = os.path.join(data_dir, "foods.json")
    harmful_path = os.path.join(data_dir, "ingredients.json")

    if logger:
        logger.info("Seeding from %s (reset=%s)", data_dir, reset)

    if reset:
        _delete_all_rows_preserve_schema(logger=logger)
        # pass

    # 1) Seed brands exactly as defined by brands.json
    if logger:
        logger.info("=" * 60)
        logger.info("PHASE 1: Seeding brands from %s", brands_path)
    seed_brands(brands_path, logger=logger)

    # 2) Seed allowed ingredients and harmful metadata from ingredients.json
    #    Ingredients are created only for rows in this file
    if logger:
        logger.info("=" * 60)
        logger.info("PHASE 2: Seeding harmful ingredients from %s", harmful_path)
    seed_harmful(harmful_path, logger=logger)

    # Build allowed sets for filtering links
    if logger:
        logger.info("=" * 60)
        logger.info("Building allowed sets for filtering links")
    try:
        brands_data = _read_json(brands_path)
        allowed_brand_names: Set[str] = { (row.get("name") or "").strip().lower() for row in brands_data if (row.get("name") or "").strip() }
    except Exception:
        allowed_brand_names = set()
    try:
        ing_data = _read_json(harmful_path)
        # Use 'name' directly; do not depend on 'cleanName'
        allowed_ingredient_keys: Set[str] = { (row.get("name") or "").strip().lower() for row in ing_data if (row.get("name") or "").strip() }
    except Exception:
        allowed_ingredient_keys = set()

    # 3) Seed foods, linking only to allowed brands/ingredients; never creating new ones beyond allowed sets
    if logger:
        logger.info("=" * 60)
        logger.info("PHASE 3: Seeding foods from %s", foods_path)
    seed_foods(foods_path, allowed_brand_names=allowed_brand_names, allowed_ingredient_keys=allowed_ingredient_keys, logger=logger)

    # 4) Populate brand_ingredients association table
    if logger:
        logger.info("=" * 60)
        logger.info("PHASE 4: Populating brand_ingredients association table")
    
    # BLOCK A: Derive from food relationships
    links_from_foods = link_brand_ingredients_from_foods(logger=logger)
    
    # BLOCK B: Add from scraped JSON
    links_from_json = link_brand_ingredients_from_json(harmful_path, logger=logger)
    
    if logger:
        total_brand_ingredient_links = links_from_foods + links_from_json
        logger.info(f"✓ Total brand-ingredient links created: {total_brand_ingredient_links}")

    # 5) Optional enrichment
    do_enrich = (os.getenv("SEED_ENRICH", "1") in {"1", "true", "TRUE", "yes"})
    print(f"do_enrich: {do_enrich}")
    print(f"enrich_brand_images: {enrich_brand_images}")
    print(f"enrich_ingredient_images: {enrich_ingredient_images}")
    print(f"enrich_food_images: {enrich_food_images}")
    if do_enrich and enrich_brand_images is not None:
        if logger:
            logger.info("Starting image enrichment after seeding")
        b = enrich_brand_images(limit=500, logger=logger)
        if logger:
            logger.info("Brand image enrichment updated=%d", b)
        hi = enrich_ingredient_images(limit=1000, logger=logger)
        if logger:
            logger.info("Ingredient image enrichment updated=%d", hi)
        f = enrich_food_images(limit=1000, logger=logger)
        if logger:
            logger.info("Food image enrichment updated=%d", f)
    elif do_enrich:
        if logger:
            logger.warning("Image enrichment requested but enrich functions not available due to missing dependencies")



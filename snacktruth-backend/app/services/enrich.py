from typing import Optional, List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
from sqlalchemy import or_, text
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm import joinedload
from ..extensions import db
from ..models import Brand, Food, Ingredient, HarmfulIngredient
from .images import get_best_image, get_best_food_image


def _is_postgresql() -> bool:
    """Check if the database backend is PostgreSQL."""
    return db.engine.dialect.name == 'postgresql'


def enrich_brand_images(limit: Optional[int] = None, logger=None, batch_size: int = 100, max_workers: int = 12) -> int:
    """Incrementally fetch brand logos for brands missing media.logoPhoto.
    Processes in parallel HTTP calls; commits in batches for speed.
    """
    if logger:
        logger.info("enrich_brand_images start limit=%s batch_size=%d workers=%d", limit, batch_size, max_workers)

    # Filter for brands missing logoPhoto using database-specific JSON syntax
    if _is_postgresql():
        # PostgreSQL: use ->> operator to access JSON field as text
        base = Brand.query.filter(or_(Brand.media.is_(None), text("brands.media->>'logoPhoto' IS NULL")))
    else:
        # SQLite: use json_extract function
        base = Brand.query.filter(or_(Brand.media.is_(None), text("json_extract(brands.media, '$.logoPhoto') IS NULL")))

    if limit:
        base = base.limit(limit)

    candidates: List[Brand] = list(base)
    updated = 0
    scanned = 0

    def task(b: Brand) -> Tuple[int, Optional[str]]:
        media = b.media or {}
        if media.get("logoPhoto"):
            return (b.id, None)
        url = get_best_image(b.name, "brand")
        return (b.id, url)

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i : i + batch_size]
        results: List[Tuple[int, Optional[str]]] = []
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futures = {ex.submit(task, b): b for b in batch}
            for fut in as_completed(futures):
                scanned += 1
                bid, url = fut.result()
                if url:
                    b = next((x for x in batch if x.id == bid), None)
                    if b is not None:
                        media = b.media or {}
                        media["logoPhoto"] = url
                        b.media = media
                        flag_modified(b, "media")
                        updated += 1
                if logger and scanned % 100 == 0:
                    logger.info("enrich_brand_images progress scanned=%d updated=%d", scanned, updated)
        if updated:
            db.session.commit()

    if logger:
        logger.info("enrich_brand_images done updated=%d scanned=%d", updated, scanned)
    return updated


def enrich_ingredient_images(limit: Optional[int] = None, logger=None, batch_size: int = 200, max_workers: int = 12) -> int:
    """Fetch ingredient images for harmful ingredients missing media.image in parallel.
    Commits in batches.
    """
    if logger:
        logger.info("enrich_ingredient_images start limit=%s batch_size=%d workers=%d", limit, batch_size, max_workers)

    # Filter for harmful ingredients missing image using database-specific JSON syntax
    if _is_postgresql():
        # PostgreSQL: use ->> operator to access JSON field as text
        base = HarmfulIngredient.query.filter(
            or_(
                HarmfulIngredient.media.is_(None),
                text("harmful_ingredients.media->>'image' IS NULL"),
            )
        )
    else:
        # SQLite: use json_extract function
        base = HarmfulIngredient.query.filter(
            or_(
                HarmfulIngredient.media.is_(None),
                text("json_extract(harmful_ingredients.media, '$.image') IS NULL"),
            )
        )

    if limit:
        base = base.limit(limit)

    # Eager-load related Ingredient to avoid lazy-loads in worker threads
    candidates: List[HarmfulIngredient] = list(
        base.options(joinedload(HarmfulIngredient.ingredient))
    )
    updated = 0
    scanned = 0

    def task(ingredient_id: int, ingredient_name: Optional[str], has_image: bool) -> Tuple[int, Optional[str]]:
        if has_image:
            return (ingredient_id, None)
        if not ingredient_name:
            return (ingredient_id, None)
        url = get_best_image(ingredient_name, "ingredient")
        return (ingredient_id, url)

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i : i + batch_size]
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            futures = {
                ex.submit(
                    task,
                    hi.ingredient_id,
                    hi.ingredient.name if getattr(hi, "ingredient", None) else None,
                    bool((hi.media or {}).get("image")),
                ): hi
                for hi in batch
            }
            for fut in as_completed(futures):
                scanned += 1
                iid, url = fut.result()
                if url:
                    hi = next((x for x in batch if x.ingredient_id == iid), None)
                    if hi is not None:
                        media = hi.media or {}
                        media["image"] = url
                        hi.media = media
                        flag_modified(hi, "media")
                        updated += 1
                if logger and scanned % 100 == 0:
                    logger.info("enrich_ingredient_images progress scanned=%d updated=%d", scanned, updated)
        if updated:
            db.session.commit()

    if logger:
        logger.info("enrich_ingredient_images done updated=%d scanned=%d", updated, scanned)
    return updated


def enrich_food_images(limit: Optional[int] = None, logger=None, batch_size: int = 100, max_workers: int = 15) -> int:
    """Fetch food photos from OFF search API for foods missing media.photo.
    - Only processes missing items (incremental)
    - Batches DB commits
    - Runs HTTP lookups concurrently
    """
    if logger:
        logger.info("")
        logger.info("=== ENRICH FOOD IMAGES START ===")
        logger.info("enrich_food_images start limit=%s batch_size=%d workers=%d", limit, batch_size, max_workers)

    # Narrow candidates using database-specific JSON syntax
    if _is_postgresql():
        # PostgreSQL: use ->> operator to access JSON field as text
        base = Food.query.filter(or_(Food.media.is_(None), text("foods.media->>'photo' IS NULL")))
    else:
        # SQLite: use json_extract function
        base = Food.query.filter(or_(Food.media.is_(None), text("json_extract(foods.media, '$.photo') IS NULL")))

    if limit:
        base = base.limit(limit)

    candidates: List[Food] = list(base)
    if logger:
        logger.info("enrich_food_images found %d candidate foods missing images", len(candidates))
    updated = 0
    scanned = 0

    def task(food_id: int, food_name: str, brand_name: Optional[str], has_image: bool) -> Tuple[int, Optional[str]]:
        if has_image:
            if logger:
                logger.debug("enrich_food_images food %d '%s' already has photo, skipping", food_id, food_name)
            return (food_id, None)

        if logger:
            logger.debug("")
            logger.debug("--- PROCESSING FOOD %d '%s' (brand: %s) ---", food_id, food_name, brand_name or "None")

        url = get_best_food_image(food_name, brand_name, logger=logger)
        if url:
            if logger:
                logger.debug("enrich_food_images food %d '%s' found image: %s", food_id, food_name, url)
                logger.debug("--- FOOD %d SUCCESS ---", food_id)
        else:
            if logger:
                logger.debug("enrich_food_images food %d '%s' no image found after all queries", food_id, food_name)
                logger.debug("--- FOOD %d FAILED ---", food_id)
        return (food_id, url)

    for i in range(0, len(candidates), batch_size):
        batch = candidates[i : i + batch_size]
        if logger:
            logger.info("")
            logger.info("=== BATCH %d-%d of %d START ===", i+1, min(i+batch_size, len(candidates)), len(candidates))
            logger.info("enrich_food_images processing batch %d-%d of %d", i+1, min(i+batch_size, len(candidates)), len(candidates))
        batch_updated = 0
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            # Prepare data for thread-safe access
            batch_data = []
            for f in batch:
                media = f.media or {}
                has_image = bool(media.get("photo"))
                brand_name = f.brand.name if f.brand else None
                batch_data.append((f.id, f.name, brand_name, has_image, f))

            futures = {ex.submit(task, food_id, food_name, brand_name, has_image): (food_id, f_obj)
                      for food_id, food_name, brand_name, has_image, f_obj in batch_data}

            for fut in as_completed(futures):
                scanned += 1
                result_fid, url = fut.result()
                expected_fid, f_obj = futures[fut]  # Get the food object back
                assert result_fid == expected_fid  # Sanity check
                if url:
                    media = f_obj.media or {}
                    media["photo"] = url
                    f_obj.media = media
                    flag_modified(f_obj, "media")
                    updated += 1
                    batch_updated += 1

                if logger and scanned % 50 == 0:
                    logger.info("enrich_food_images progress scanned=%d updated=%d (%.1f%% success rate)",
                              scanned, updated, (updated/scanned*100) if scanned > 0 else 0)

        batch_success_rate = (batch_updated/len(batch)*100) if len(batch) > 0 else 0
        if logger:
            logger.info("")
            logger.info("=== BATCH %d-%d of %d END ===", i+1, min(i+batch_size, len(candidates)), len(candidates))
            logger.info("enrich_food_images batch completed: %d scanned, %d updated (%.1f%% success rate)",
                      len(batch), batch_updated, batch_success_rate)
        if batch_updated:
            db.session.commit()

    if logger:
        success_rate = (updated/scanned*100) if scanned > 0 else 0
        logger.info("")
        logger.info("=== ENRICH FOOD IMAGES COMPLETE ===")
        logger.info("enrich_food_images done updated=%d scanned=%d (%.1f%% success rate)",
                   updated, scanned, success_rate)
        logger.info("")
    return updated



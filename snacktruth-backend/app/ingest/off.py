import requests
from typing import Dict, Any, List
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app import db
from app.models import Food, Brand, Ingredient, HarmfulIngredient

OFF_BASE = "https://world.openfoodfacts.org"

def _safe(d, *path, default=None):
    cur = d
    for k in path:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return default
    return cur

def _session_with_retries() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=5,                # up to 5 retries
        backoff_factor=0.6,     # 0.6, 1.2, 2.4, ...
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s

def _normalized_ingredients(product: Dict[str, Any]) -> List[str]:
    names: List[str] = []
    # OFF may provide a structured list
    if isinstance(product.get("ingredients"), list):
        for it in product["ingredients"]:
            n = (it.get("text") or it.get("id") or "").strip()
            if n:
                names.append(n)
    else:
        # Fallback to plain text: split on commas and semicolons, keep simple
        txt = (product.get("ingredients_text") or "")
        txt = txt.replace(",", "\n").replace(";", "\n")
        for raw in txt.splitlines():
            n = raw.strip()
            if n:
                names.append(n)
    # de-duplicate case-insensitively, preserve order
    seen, out = set(), []
    for n in names:
        low = n.lower()
        if low not in seen:
            seen.add(low)
            out.append(n)
    return out[:60]

# harmful mapping is provided by the controller (routes) to avoid tight coupling

def fetch_off_products(brand_name: str, page_size: int = 10) -> List[Dict[str, Any]]:
    """
    Fetch products for a brand from OFF search v2 with retries and a generous timeout.
    We also default to a smaller page_size to reduce payload size.
    """
    fields = ",".join([
        "product_name", "brands", "ingredients_text", "image_url",
        "nutriments", "categories", "countries"
    ])
    url = f"{OFF_BASE}/api/v2/search"
    params = {
        "brands": brand_name,
        "fields": fields,
        "page_size": page_size,
    }

    s = _session_with_retries()
    # timeout=(connect_timeout, read_timeout)
    r = s.get(url, params=params, timeout=(5, 450))
    r.raise_for_status()
    data = r.json()
    return data.get("products", [])

def upsert_from_off_product(p: Dict[str, Any], harmful_map: Dict[str, Dict[str, Any]] | None = None):
    name = (p.get("product_name") or "").strip()
    if not name:
        return None

    # OFF "brands" may be comma-separated
    brand_names: List[str] = []
    raw = p.get("brands")
    if isinstance(raw, str):
        brand_names = [b.strip() for b in raw.split(",") if b.strip()]

    nutr = p.get("nutriments", {})
    nutritional_value = {
        "energy_kcal": _safe(nutr, "energy-kcal_100g", default=None),
        "fat_g": _safe(nutr, "fat_100g", default=None),
        "carbohydrates_g": _safe(nutr, "carbohydrates_100g", default=None),
        "proteins_g": _safe(nutr, "proteins_100g", default=None),
    }

    # Use first brand if present (Food has single brand)
    brand_obj = None
    if brand_names:
        bn0 = brand_names[0]
        brand_obj = Brand.query.filter_by(name=bn0).first()
        if not brand_obj:
            brand_obj = Brand(name=bn0)
            db.session.add(brand_obj)

    gf = Food.query.filter_by(name=name).first()
    if not gf:
        gf = Food(name=name)
        db.session.add(gf)

    gf.average_price = None
    gf.characteristics = []
    gf.nutritional_value = nutritional_value
    gf.ingredients_text = p.get("ingredients_text")
    gf.media = {"photo": p.get("image_url")}
    if brand_obj is not None:
        gf.brand = brand_obj

    # Link ingredients
    names = _normalized_ingredients(p)
    linked: List[Ingredient] = []
    for raw_name in names:
        name = raw_name.strip()
        if not name:
            continue
        ing = Ingredient.query.filter(Ingredient.name.ilike(name)).first()
        if not ing:
            ing = Ingredient(name=name)
            db.session.add(ing)
        if ing not in gf.ingredients:
            gf.ingredients.append(ing)
        linked.append(ing)

        # If known harmful, upsert mapping using injected map
        if harmful_map is not None:
            key = name.lower()
            meta = harmful_map.get(key)
            if meta is not None:
                existing = HarmfulIngredient.query.filter_by(ingredient_id=ing.id).first()
                if not existing:
                    hi = HarmfulIngredient(
                        ingredient=ing,
                        category=meta.get("whyHarmful"),
                        note=meta.get("useCase"),
                    )
                    db.session.add(hi)

    return gf

def ingest_brand_from_off(brand_name: str, limit: int = 10) -> int:
    """
    Pull a small page (10) first; you can call this multiple times or increase later.
    """
    try:
        products = fetch_off_products(brand_name, page_size=limit)
    except requests.exceptions.Timeout:
        print(f"[OFF] Timeout while fetching brand '{brand_name}'. Try smaller limit or rerun.")
        return 0
    except requests.RequestException as e:
        print(f"[OFF] HTTP error for brand '{brand_name}': {e}")
        return 0

    count = 0
    for p in products:
        if upsert_from_off_product(p):
            count += 1
    db.session.commit()
    return count

# New service-style helpers used by routes.py
def fetch_off_search_products(search_terms: str, page_size: int, pages: int, logger=None) -> List[Dict[str, Any]]:
    fields = ",".join([
        "product_name",
        "ingredients_text",
        "image_url",
        "nutriments",
    ])
    url = f"{OFF_BASE}/api/v2/search"
    base_params = {
        "fields": fields,
        "page_size": page_size,
    }
    if search_terms:
        base_params["search_terms"] = search_terms

    all_products: List[Dict[str, Any]] = []
    s = _session_with_retries()
    for page in range(1, pages + 1):
        params = dict(base_params)
        params["page"] = page
        try:
            r = s.get(url, params=params, timeout=(5, 450))
            r.raise_for_status()
            data = r.json()
        except requests.Timeout:
            if logger:
                logger.warning("OFF timeout on page %d; skipping", page)
            continue
        except requests.RequestException as e:
            if logger:
                logger.error("OFF request failed on page %d: %s", page, e)
            continue
        products = data.get("products", [])
        all_products.extend(products)
        if len(products) < page_size:
            break
    return all_products

def upsert_food_from_off_product(p: Dict[str, Any], harmful_map: Dict[str, Dict[str, Any]] | None = None):
    return upsert_from_off_product(p, harmful_map)

def ingest_from_off_search(search_terms: str, page_size: int, pages: int, logger=None, harmful_map: Dict[str, Dict[str, Any]] | None = None):
    products = fetch_off_search_products(search_terms, page_size, pages, logger)
    stored: List[Food] = []
    for p in products:
        f = upsert_from_off_product(p, harmful_map)
        if f is not None:
            stored.append(f)
    db.session.commit()
    return stored

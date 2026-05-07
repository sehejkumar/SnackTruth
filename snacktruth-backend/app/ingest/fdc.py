import os, requests
from typing import Dict, Any, List
from app import db
from app.models import GenericFood   # <-- keep this at top, outside functions

def search_fdc(query: str, page_size: int = 10) -> List[Dict[str, Any]]:
    FDC_KEY = os.getenv("FDC_API_KEY")
    assert FDC_KEY, "Missing FDC_API_KEY in environment"
    url = "https://api.nal.usda.gov/fdc/v1/foods/search"
    params = {"api_key": FDC_KEY, "query": query, "pageSize": page_size, "dataType": "Branded"}
    r = requests.get(url, params=params, timeout=(5, 45))
    r.raise_for_status()
    return r.json().get("foods", [])

def upsert_from_fdc_item(item: Dict[str, Any]):
    name = (item.get("description") or "").strip()
    if not name:
        return None

    nutrients = {n.get("nutrientName"): n.get("value") for n in item.get("foodNutrients", []) if isinstance(n, dict)}
    nutritional_value = {
        "energy_kcal": nutrients.get("Energy"),
        "fat_g": nutrients.get("Total lipid (fat)"),
        "carbohydrates_g": nutrients.get("Carbohydrate, by difference"),
        "proteins_g": nutrients.get("Protein"),
    }

    gf = GenericFood.query.filter_by(name=name).first()
    if not gf:
        gf = GenericFood(name=name)
        db.session.add(gf)

    gf.nutritional_value = {k: (float(v) if v is not None else None) for k, v in nutritional_value.items()}
    return gf

def ingest_from_fdc(query: str, limit: int = 10) -> int:
    items = search_fdc(query, page_size=limit)
    count = 0
    for it in items:
        if upsert_from_fdc_item(it):
            count += 1
    db.session.commit()
    return count

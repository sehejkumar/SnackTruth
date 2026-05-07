Seeding and Enrichment Runbook
==============================

Environment
-----------
- App factory: `wsgi.py` / `app.create_app()`
- DB URL: `DATABASE_URL` (defaults to `sqlite:///dev.db`)
- Disable startup seeding: set `SEED_RESET=0` (recommended during migrations)
- Disable enrichment HTTP calls: `SEED_ENRICH=0`

Migrations
----------
1) Ensure FLASK_APP is set:
   - `export FLASK_APP=wsgi.py`
2) Apply migrations (local SQLite dev DB):
   - `DATABASE_URL="sqlite:///instance/dev.db" flask db upgrade`
3) Production / remote DB:
   - `flask db upgrade` (uses `DATABASE_URL` from `.env`)

Schema expectations after the latest migration:
- `foods` includes `upc`, `category`, `serving_size` (JSON), `food_attributes` (JSON), `scores` (JSON), `harmful_ingredients` (JSON array of names), `brand_name`, and index `ix_foods_upc`
- `harmful_ingredients` includes `specific_foods` (JSON) and `brands` (JSON)
- `ingredients` includes `clean_name`, `why_harmful`, `use_case`, `overconsumption`, `where_produced`, `alternatives` (JSON), `media` (JSON), `specific_foods` (JSON), `brands` (JSON)
- Foreign key `foods.brand_id` is created with `ON DELETE SET NULL`

Seeding
-------
Run a one-off seed (recommended):

```
SEED_ENRICH=0 python - <<'PY'
from app import create_app
from app.seeder import seed_db
app = create_app()
with app.app_context():
    seed_db(reset=True, logger=app.logger)
    print('Seeding completed')
PY
```

Notes:
- Brands are seeded from `snacktruth-app/public/brands.json`
- Harmful ingredient metadata is seeded from `snacktruth-app/public/ingredients.json`
- Foods are seeded from `snacktruth-app/public/foods.json`
- Brand↔Ingredient links are derived at request time (not persisted)
- `seed_foods` aggregates `upc`, `category`, `servingSize`, `foodAttributes`, and `scores` across duplicate entries
- `seed_foods` now persists `harmfulIngredients` (string list) and `brand_name` alongside relational links
- `_map_nutritional_value` now persists ten core nutrient metrics (energy, fats, carbs, proteins, fiber, sugars, cholesterol, sodium)
- `seed_harmful` sets `Ingredient.clean_name` from `cleanName`

Enrichment
----------
To enrich images (optional, network required):
```
curl -X POST :5000/api/images/enrich -H 'Content-Type: application/json' -d '{"type":"food","limit":500}'
```
Use `type` as `"brand" | "ingredient" | "food"`, or omit to run all.

Rollback
--------
- Use Alembic to downgrade one step if needed:
  - `flask db downgrade -1`
- If a seed run introduced bad data, reseed:
  - `SEED_ENRICH=0 python -c "from app.seeder import seed_db; from app import create_app; app=create_app();\nwith app.app_context(): seed_db(reset=True)"`

Validation quick checks
-----------------------
- Foods table sanity:
  - `SELECT upc, category, brand_name, json_extract(serving_size, '$.unit'), harmful_ingredients FROM foods LIMIT 5;`
- Nutritional payload:
  - Ensure `json_extract(nutritional_value, '$.saturated_fat_g')` returns data
- Harmful ingredient metadata:
  - `SELECT json_array_length(specific_foods), json_array_length(brands) FROM harmful_ingredients LIMIT 5;`
- Ingredient metadata:
  - `SELECT name, clean_name, why_harmful, use_case, json_array_length(specific_foods), json_array_length(alternatives) FROM ingredients LIMIT 5;`
- UPC index usage (SQLite example):
  - `EXPLAIN QUERY PLAN SELECT * FROM foods WHERE upc = '...'` → should show use of `ix_foods_upc`



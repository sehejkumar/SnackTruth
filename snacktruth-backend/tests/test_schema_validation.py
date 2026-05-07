import os

import pytest
from sqlalchemy import inspect, text

from app import create_app
from app.extensions import db
from app.models import Brand, Food, Ingredient, HarmfulIngredient
from app.seeder import _map_nutritional_value


@pytest.fixture()
def app_with_sample_data():
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    app = create_app()
    app.config.update(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        }
    )

    ctx = app.app_context()
    ctx.push()
    db.create_all()
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_foods_upc ON foods (upc)"))

    primary_brand = Brand(name="Primary Brand")
    secondary_brand = Brand(name="Secondary Brand")
    ingredient = Ingredient(name="Test Ingredient")

    harmful = HarmfulIngredient(
        ingredient=ingredient,
        category="Colorant",
        why_harmful="May cause sensitivity",
        use_case="Coloring",
        specific_foods=["Example Food"],
        brands=["Primary Brand", "Secondary Brand"],
    )

    food = Food(
        name="Example Food",
        brand=primary_brand,
        upc="0001112223334",
        category="Snacks",
        serving_size={"text": "1 bar", "grams": "50", "unit": "g"},
        food_attributes=["en:snacks", "en:vegetarian"],
        scores={
            "nova_group": 3,
            "nutriscore_grade": "b",
            "nutrient_levels": {
                "fat": "low",
                "salt": "low",
                "saturated-fat": "low",
                "sugars": "moderate",
            },
        },
        nutritional_value={
            "energy_kcal": 200,
            "fat_g": 5,
            "saturated_fat_g": 1,
            "trans_fat_g": 0,
            "cholesterol_mg": 0,
            "sodium_mg": 150,
            "carbohydrates_g": 30,
            "fiber_g": 3,
            "sugars_g": 12,
            "proteins_g": 6,
        },
        media={"photo": "https://example.com/food.jpg"},
        harmful_ingredients=["Sugar (sucrose)", "Salt"],
        brand_name="Primary Brand",
    )
    food.ingredients.append(ingredient)
    food.brands.append(primary_brand)
    food.brands.append(secondary_brand)

    db.session.add_all(
        [primary_brand, secondary_brand, ingredient, harmful, food]
    )
    db.session.commit()

    yield app, food.id, harmful.ingredient_id

    db.session.remove()
    db.drop_all()
    ctx.pop()


def test_food_has_extended_fields(app_with_sample_data):
    app, food_id, _ = app_with_sample_data
    with app.app_context():
        food = db.session.get(Food, food_id)
        payload = food.to_dict(include_brand=True, include_ingredients=True)
        assert payload["upc"] == "0001112223334"
        assert payload["category"] == "Snacks"
        assert payload["serving_size"]["unit"] == "g"
        assert payload["food_attributes"] == ["en:snacks", "en:vegetarian"]
        assert payload["scores"]["nutriscore_grade"] == "b"
        assert payload["brand_name"] == "Primary Brand"
        assert payload["brandName"] == "Primary Brand"
        assert payload["harmful_ingredients"] == ["Sugar (sucrose)", "Salt"]
        assert payload["harmfulIngredients"] == ["Sugar (sucrose)", "Salt"]
        assert payload["harmfulIngredientNames"] == ["Sugar (sucrose)", "Salt"]


def test_food_upc_index(app_with_sample_data):
    app, *_ = app_with_sample_data
    with app.app_context():
        inspector = inspect(db.engine)
        assert any(
            idx["name"] == "ix_foods_upc" for idx in inspector.get_indexes("foods")
        ), "Expected ix_foods_upc index to exist"


def test_harmful_ingredients_has_json_fields(app_with_sample_data):
    app, _, harmful_id = app_with_sample_data
    with app.app_context():
        harmful = db.session.get(HarmfulIngredient, harmful_id)
        payload = harmful.to_dict()
        assert payload["specificFoods"][0] == "Example Food"
        assert set(payload["brands"]) == {"Primary Brand", "Secondary Brand"}


def test_nutritional_value_complete():
    source = {
        "energyKcal": 111,
        "fatG": 2,
        "saturatedFatG": 0.5,
        "transFatG": 0.0,
        "cholesterolMg": 3,
        "sodiumMg": 40,
        "carbohydratesG": 18,
        "fiberG": 4,
        "sugarsG": 9,
        "proteinsG": 7,
    }
    mapped = _map_nutritional_value(source)
    expected_keys = {
        "energy_kcal",
        "fat_g",
        "saturated_fat_g",
        "trans_fat_g",
        "cholesterol_mg",
        "sodium_mg",
        "carbohydrates_g",
        "fiber_g",
        "sugars_g",
        "proteins_g",
    }
    assert set(mapped.keys()) == expected_keys
    assert mapped["saturated_fat_g"] == 0.5


def test_brand_food_relationships(app_with_sample_data):
    app, food_id, _ = app_with_sample_data
    with app.app_context():
        food = db.session.get(Food, food_id)
        assert food.brand.name == "Primary Brand"
        brand_names = {brand.name for brand in food.brands}
        assert brand_names == {"Primary Brand", "Secondary Brand"}
        assert food.brand_name == "Primary Brand"
        assert food.harmful_ingredients == ["Sugar (sucrose)", "Salt"]


def test_api_response_includes_new_fields(app_with_sample_data):
    app, food_id, _ = app_with_sample_data
    client = app.test_client()
    response = client.get(f"/api/foods/{food_id}")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["upc"] == "0001112223334"
    assert payload["serving_size"]["text"] == "1 bar"
    assert payload["scores"]["nova_group"] == 3
    assert payload["food_attributes"] == ["en:snacks", "en:vegetarian"]
    assert payload["brandName"] == "Primary Brand"
    assert payload["harmfulIngredientNames"] == ["Sugar (sucrose)", "Salt"]
    assert payload["harmfulIngredients"] == ["Sugar (sucrose)", "Salt"]


def test_ingredient_clean_name_field(app_with_sample_data):
    app, _, harmful_id = app_with_sample_data
    with app.app_context():
        harmful = db.session.get(HarmfulIngredient, harmful_id)
        ingredient = db.session.get(Ingredient, harmful.ingredient_id)
        data = ingredient.to_dict()
        assert data["clean_name"] == "Test Ingredient"
        assert data["cleanName"] == "Test Ingredient"


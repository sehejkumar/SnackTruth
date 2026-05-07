import pytest
import sys
import os

# Add the parent directory to Python path so we can import app
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from app.extensions import db
from app.models import Brand, Food, Ingredient, HarmfulIngredient

@pytest.fixture
def client():
    """Create a Flask test client with an in-memory database."""
    os.environ["DATABASE_URL"] = "sqlite:///:memory:"
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False
    })

    with app.app_context():
        db.drop_all()
        db.create_all()

        # --- Seed Sample Data (Corrected Logic) ---
        
        # 1. Create a standard ingredient
        salt = Ingredient(name="Salt")
        
        # 2. Create the main ingredient that will be harmful
        hfcs = Ingredient(name="High Fructose Corn Syrup")

        # 3. Create the harmful details and link them via the relationship
        harmful_details = HarmfulIngredient(
            category="Sweetener",
            description="Linked to obesity and metabolic disorders",
            source_url="https://example.com",
            ingredient=hfcs  # Assign the ingredient object here
        )
        
        # 4. Create brand and food
        brand = Brand(name="TestBrand")
        food = Food(name="TestFood", brand=brand)
        
        # 5. Add the ingredients to the food
        food.ingredients.append(salt)
        food.ingredients.append(hfcs)
        
        # 6. Add all objects to the session
        db.session.add(brand)
        db.session.add(food)
        db.session.add(salt)
        db.session.add(hfcs)
        db.session.add(harmful_details)
        
        # 7. Commit everything at once
        db.session.commit()

        yield app.test_client()

        db.session.remove()
        db.drop_all()
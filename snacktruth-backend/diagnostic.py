# Create a simple diagnostic script - diagnostic.py
from app import create_app
from app.extensions import db
from app.models import Food

app = create_app()
with app.app_context():
    print("=== DATABASE SCHEMA CHECK ===")
    
    # Check if Food model has the expected fields
    food_columns = [column.name for column in Food.__table__.columns]
    print("Food table columns:", food_columns)
    
    # Check sample data
    print("\n=== SAMPLE FOOD DATA ===")
    foods = Food.query.limit(10).all()
    for food in foods:
        print(f"ID: {food.id} | Name: {food.name} | Price: {food.average_price}")

# Run with: python diagnostic.py
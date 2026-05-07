import os
import json
from flask import Blueprint, jsonify, current_app, abort
from .utils import load_data 


visualizations_api = Blueprint("visualizations_api", __name__)




@visualizations_api.route('/api/ingredient_counts')
def get_ingredient_counts():
    """
    FOR THE BAR CHART: (This is working)
    Returns the number of foods linked to each harmful ingredient.
    """
    ingredients_data = load_data('ingredients.json')
    if ingredients_data is None:
        return jsonify({"error": "Ingredient data not found"}), 500

    counts = []
    for ingredient in ingredients_data:
        counts.append({
            "name": ingredient.get('name', 'Unknown'),
            "count": len(ingredient.get('specificFoods', [])) 
        })
    
    counts.sort(key=lambda x: x['count'], reverse=True)
    return jsonify(counts)


@visualizations_api.route('/api/brand_ingredient_counts')
def get_brand_ingredient_counts():
    """
    FOR THE PIE CHART: (This is the NEW endpoint)
    Returns the top 10 brands ranked by their count of
    unique harmful ingredients.
    """
    brands_data = load_data('brands.json')
    if brands_data is None:
        return jsonify({"error": "Brand data not found"}), 500

    brand_counts = []
    for brand in brands_data:
        brand_counts.append({
            "name": brand.get('name', 'Unknown Brand'),
           
            "count": len(brand.get('harmfulIngredients', []))
        })

   
    brand_counts.sort(key=lambda x: x['count'], reverse=True)

 
    top_10 = brand_counts[:10]

    
    if len(brand_counts) > 10:
        other_count = sum(item['count'] for item in brand_counts[10:])
        if other_count > 0:
            top_10.append({"name": "All Other Brands", "count": other_count})

    return jsonify(top_10)


@visualizations_api.route('/api/food_macros')
def get_food_macros():
    """
    FOR THE BUBBLE CHART: (This is the FIX for the server error)
    Returns the sugar, fat, and sodium for each food.
    """
    foods_data = load_data('foods.json')
    if foods_data is None:
        return jsonify({"error": "Food data not found"}), 500

    macros_list = []
    for food in foods_data:
        category_str = food.get('category')
        first_category = "Unknown"
        
        
        if isinstance(category_str, str) and category_str:
            first_category = category_str.split(',')[0].strip()
            
        
        nutri_values = food.get('nutritionalValue')
        if not isinstance(nutri_values, dict):
            nutri_values = {} 

        macros_list.append({
            "id": food.get('id'),
            "name": food.get('name', 'Unknown Food'),
            
            "sugar": nutri_values.get('sugarsG', 0),
            "fat": nutri_values.get('fatG', 0),
            "sodium": nutri_values.get('sodiumMg', 0),
            "category": first_category
        })
        
    return jsonify(macros_list)


@visualizations_api.route('/api/nova_distribution')
def get_nova_distribution():
    """
    This is the old, broken endpoint. 
    We'll leave it here but make it return a helpful message.
    """
    return jsonify({
        "error": "NOVA data is incomplete.",
        "message": "Please use the /api/brand_ingredient_counts endpoint instead."
    }), 404
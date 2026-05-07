'''
This file gets food data from the FDC Nutrient Data API and
enriches it with data from the Open Food Facts (OFF) API.

This version is "Ingredient-First" to ensure all foods are 
linked to the harmful ingredients list.
'''

import requests
import json
import time
import os
import re
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv('FDC_API_KEY')
FDC_SEARCH_URL = 'https://api.nal.usda.gov/fdc/v1/foods/search'
FDC_DETAIL_URL = 'https://api.nal.usda.gov/fdc/v1/food/'
OFF_DETAIL_URL = 'https://world.openfoodfacts.org/api/v2/product/'

# --- MODIFIED: Set a target number of foods per ingredient ---
FOODS_PER_INGREDIENT = 5
PAGE_SIZE = 10 # Search for 10, but we'll only take the first 5

# --- MODIFIED: These filenames are read/written by the scripts ---
INGREDIENTS_FILE = 'harmfulIngredients.json' # Input from ingredient_scraper
OUTPUT_INGREDIENTS_FILE = 'ingredients.json' # Output for seeder
FOODS_FILE = 'foods.json' # Output for seeder

def loadIngredients():
    try:
        # --- MODIFIED: Load from the correct input file ---
        with open(INGREDIENTS_FILE,'r', encoding='utf-8') as f:
            ingredients = json.load(f)
            # Create map using cleanName, e.g., "titanium dioxide": {...}
            ingredientMap = {item['cleanName'].lower() : item for item in ingredients}
            return ingredients, ingredientMap
    except FileNotFoundError:
        print(f"Error: {INGREDIENTS_FILE} not found. Please run ingredient_scraper.py first.")
        return [],{}

def processRawFoodData(fdc_data, off_data=None):
    if not off_data:
        off_data = {}

    def getLabelNutrient(nutrient_name):
        label_data = fdc_data.get('labelNutrients', {})
        if not label_data:
            return 0
        return label_data.get(nutrient_name, {}).get('value', 0)

    attributes = []
    for attr in fdc_data.get('foodAttributes', []):
        if 'value' in attr:
            attributes.append(attr['value'])
            
    attributes.extend(off_data.get('allergens_hierarchy', []))
    attributes.extend(off_data.get('traces_hierarchy', []))
    additives_tags = off_data.get('additives_tags', [])
    ingredients_tags = off_data.get('ingredients_hierarchy', [])
    _off_tags = additives_tags + ingredients_tags
    
    brand_name = off_data.get('brands', fdc_data.get('brandOwner', 'Unknown Brand'))
    if not brand_name:
        brand_name = 'Unknown Brand'

    return {
        "id": fdc_data.get('fdcId'),
        "name": off_data.get('product_name', fdc_data.get('description', 'Unknown Food')),
        "brand_name": brand_name, 
        "upc": fdc_data.get('gtinUpc', None),
        "category": off_data.get('categories', fdc_data.get('brandedFoodCategory', None)),
        "ingredients": fdc_data.get('ingredients', ''),
        "harmful_ingredients": [], 
        "foodAttributes": list(set(attributes)),
        "_off_tags": _off_tags, 
        "youtube_video_id": None,
        "servingSize": {
            "text": off_data.get('serving_size', fdc_data.get('householdServingFullText', None)),
            "grams": off_data.get('serving_quantity', fdc_data.get('servingSize', None)),
            "unit": off_data.get('serving_quantity_unit', fdc_data.get('servingSizeUnit', None))
        },
        "nutritionalValue": {
            "energyKcal": getLabelNutrient('calories'),
            "fatG": getLabelNutrient('fat'),
            "saturatedFatG": getLabelNutrient('saturatedFat'),
            "transFatG": getLabelNutrient('transFat'),
            "cholesterolMg": getLabelNutrient('cholesterol'),
            "sodiumMg": getLabelNutrient('sodium'),
            "carbohydratesG": getLabelNutrient('carbohydrates'),
            "fiberG": getLabelNutrient('fiber'),
            "sugarsG": getLabelNutrient('sugars'),
            "proteinsG": getLabelNutrient('protein')
        },
        "scores": {
            "nova_group": off_data.get('nova_group', None),
            "nutriscore_grade": off_data.get('nutriscore_grade', None),
            "nutrient_levels": off_data.get('nutrient_levels', {})
        },
        "media": {
            "photo": off_data.get('image_front_url', None)
        }
    }

def main():
    print("Starting Food Collection (Ingredient-First)")
    ingredientsList, ingredientsMap = loadIngredients()
    if not ingredientsList:
        return
    
    rawFoods = [] 
    fdcIDsSeen = set()
    
    # --- DELETED: The entire "Broad Search" loop ---

    print("Searching for foods that have harmful ingredients")
    for currIngredient in ingredientsList:
        ingName = currIngredient['cleanName']
        print(f"searching for products containing: {ingName}...")
        
        # --- MODIFIED: Search for 10, but we'll limit to 5 ---
        params={'api_key': API_KEY, 'query': ingName, 'dataType': 'Branded',  'pageSize': PAGE_SIZE}
        try:
            response = requests.get(FDC_SEARCH_URL, params=params)
            response.raise_for_status()
            data = response.json()
            
            newlyAddedFromThisIngredient = 0
            
            for currFood in data.get('foods',[]):
                # --- ADDED: Stop after N foods per ingredient ---
                if newlyAddedFromThisIngredient >= FOODS_PER_INGREDIENT:
                    break
                    
                fdcID = currFood.get('fdcId')
                if fdcID not in fdcIDsSeen:
                    fdcIDsSeen.add(fdcID)
                    rawFoods.append(currFood)
                    newlyAddedFromThisIngredient += 1
            
            print(f"    -> Found {newlyAddedFromThisIngredient} new items. Total foods: {len(rawFoods)}")
            time.sleep(1)
        except Exception as e:
            print(f"Error occured while performing targeted search: {e}")

    print(f"\nCollected a total of {len(rawFoods)} raw food summaries.")
    print("Now fetching full details for each food... (This may take a while)")

    off_hits = 0
    off_misses = 0
    off_skips = 0
    
    # Reset links in the *loaded* ingredients list
    for currIngredient in ingredientsList:
        currIngredient['specificFoods'] = set()
        currIngredient['brands'] = set()
    
    finalFoodsList = [] 
    processed_count = 0 
    skipped_count = 0 

    for i, summaryFood in enumerate(rawFoods, start=1):
        fdcId = summaryFood.get('fdcId')
        if not fdcId:
            continue
            
        print(f"  Fetching item {i}/{len(rawFoods)} (FDC ID: {fdcId})...")
        try:
            detail_params = {'api_key': API_KEY}
            fdc_response = requests.get(f"{FDC_DETAIL_URL}{fdcId}", params=detail_params)
            fdc_response.raise_for_status()
            fdc_data = fdc_response.json()
            
            upc = fdc_data.get('gtinUpc')
            off_data = None 
            
            if upc:
                off_headers = {'User-Agent': 'SnackTruthV1 - ServerScraper'} 
                off_response = requests.get(f"{OFF_DETAIL_URL}{upc}", headers=off_headers)
                
                if off_response.status_code == 200:
                    off_json = off_response.json()
                    if off_json.get('status') == 1:
                        off_data = off_json.get('product') 
                        off_hits += 1
                        print(f"    -> UPC {upc}: HIT on Open Food Facts.")
                    else:
                        off_misses += 1 
                        print(f"    -> UPC {upc}: MISS on Open Food Facts (status 0).")
                else:
                    off_misses += 1
                    print(f"    -> UPC {upc}: MISS on Open Food Facts (status {off_response.status_code}).")
            else:
                off_skips += 1 
                print(f"    -> No UPC found in FDC data. Skipping OFF.")
            
            foodItem = processRawFoodData(fdc_data, off_data) 
            
            ingredientsLower = foodItem['ingredients'].lower()
            found_harmful = False 

            for ingredientNameLower, ingredientObj in ingredientsMap.items():
                if ingredientNameLower in ingredientsLower:
                    foodItem['harmful_ingredients'].append(ingredientObj['name'])
                    ingredientObj['specificFoods'].add(foodItem['name'])
                    ingredientObj['brands'].add(foodItem['brand_name'])
                    found_harmful = True
            
            for tag in foodItem.pop('_off_tags', []):
                clean_tag = tag.split(':')[-1].lower()
                if clean_tag in ingredientsMap:
                    ingredientObj = ingredientsMap[clean_tag]
                    if ingredientObj['name'] not in foodItem['harmful_ingredients']:
                        foodItem['harmful_ingredients'].append(ingredientObj['name'])
                        ingredientObj['specificFoods'].add(foodItem['name'])
                        ingredientObj['brands'].add(foodItem['brand_name'])
                        found_harmful = True
            
            processed_count += 1
            
            # --- MODIFIED: Save all foods that have a brand ---
            if foodItem['brand_name'] and foodItem['brand_name'] != 'Unknown Brand':
                finalFoodsList.append(foodItem)
            else:
                 skipped_count += 1
                 print(f"    -> SKIPPING (brand is missing or 'Unknown Brand').")
            
            time.sleep(1) # Keep the rate limit
            
        except Exception as e:
            print(f"    Error processing FDC ID {fdcId}: {e}")

    print("\n--- Open Food Facts Stats ---")
    print(f"Hits:    {off_hits}")
    print(f"Misses:  {off_misses}")
    print(f"Skipped: {off_skips} (No UPC in FDC data)")
    print("-----------------------------\n")

    print(f"Successfully fetched and processed {processed_count} items.")
    
    linkedIngredients = [ing for ing in ingredientsList if ing['specificFoods'] and ing['brands']]

    print("Data Cleanup")
    print(f"Found {len(ingredientsList)} total harmful Ingredients")
    print(f"Found {len(linkedIngredients)} total harmful Ingredients that are linked to foods we found")
    print(f"Skipped {skipped_count} items (missing brand).")
    print(f"Saving a total of {len(finalFoodsList)} foods.")

    for currIngredient in linkedIngredients:
        currIngredient['specificFoods'] = list(currIngredient['specificFoods'])
        currIngredient['brands'] = list(currIngredient['brands'])

    scriptDir = os.path.dirname(os.path.abspath(__file__))
    publicDir = os.path.join(scriptDir, '..', 'public')
    os.makedirs(publicDir, exist_ok=True)

    foodsOutputPath = os.path.join(publicDir, FOODS_FILE)
    with open(foodsOutputPath, 'w', encoding='utf-8') as f:
        json.dump(finalFoodsList,f,indent=2, ensure_ascii=False)
    print(f'Saved {len(finalFoodsList)} processed foods to {foodsOutputPath}')

    # --- MODIFIED: Save to the correct output file ---
    ingredientsOutputPath = os.path.join(publicDir, OUTPUT_INGREDIENTS_FILE)
    with open(ingredientsOutputPath, 'w', encoding='utf-8') as f:
        json.dump(linkedIngredients,f,indent=2, ensure_ascii=False)
    print(f'Saved {len(linkedIngredients)} processed ingredients to {ingredientsOutputPath}')

if __name__ == "__main__":
    main()
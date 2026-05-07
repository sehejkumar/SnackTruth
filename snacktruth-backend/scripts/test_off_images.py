"""
Proof of concept: Test fetching food images from OpenFoodFacts API
Matches food names from our DB against OFF search results
"""
import os
import sys

import requests
from sqlalchemy.exc import OperationalError
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DATABASE_URL", "sqlite:///dev.db")

from app import create_app
from app.models import Food
from sqlalchemy.orm.attributes import flag_modified

def clean_food_name(name):
    """Clean food name for better OFF search results"""
    # Remove text in parentheses
    if '(' in name:
        name = name.split('(')[0]
    # Remove text after comma
    if ',' in name:
        name = name.split(',')[0]
    return name.strip()

def search_off_for_image(food_name, brand_name=None):
    """
    Search OpenFoodFacts for a food and return the best image URL
    """
    search_term = clean_food_name(food_name)
    
    # If we have a brand, try with brand first
    if brand_name:
        search_with_brand = f"{brand_name} {search_term}"
        print(f"  → Trying OFF search: '{search_with_brand}'")
        result = _search_off(search_with_brand)
        if result:
            return result
    
    # Try without brand
    print(f"  → Trying OFF search: '{search_term}'")
    return _search_off(search_term)

def _search_off(search_term):
    """Helper to call OFF API"""
    try:
        params = {
            "search_terms": search_term,
            "search_simple": 1,
            "action": "process",
            "json": 1,
            "page_size": 3,  # Get top 3 results
            "fields": "product_name,image_url,image_front_url,image_front_small_url,brands"
        }
        headers = {
            "User-Agent": "SnackTruth/1.0 (snacktruth@example.com)"
        }
        
        r = requests.get(
            "https://world.openfoodfacts.org/cgi/search.pl",
            params=params,
            headers=headers,
            timeout=10
        )
        r.raise_for_status()
        data = r.json()
        
        products = data.get("products", [])
        if not products:
            print(f"    ✗ No results found")
            return None
        
        # Try to find best match
        for product in products:
            # Prefer image_front_url > image_url
            image_url = product.get("image_front_url") or product.get("image_url")
            if image_url:
                product_name = product.get("product_name", "Unknown")
                brands = product.get("brands", "Unknown")
                print(f"    ✓ Found: '{product_name}' ({brands})")
                print(f"      Image: {image_url}")
                return image_url
        
        print(f"    ✗ Found products but no images")
        return None
        
    except Exception as e:
        print(f"    ✗ Error: {e}")
        return None

def test_off_images(limit=50):
    """
    Test fetching images from OFF for foods in our database
    """
    print(f"\n{'='*80}")
    print(f"PROOF OF CONCEPT: OpenFoodFacts Image Fetching")
    print(f"Testing with {limit} foods from database")
    print(f"{'='*80}\n")
    
    app = create_app()
    with app.app_context():
        try:
            foods = Food.query.limit(limit).all()
        except OperationalError:
            message = "OpenFoodFacts smoke test requires a seeded database"
            if "PYTEST_CURRENT_TEST" in os.environ:
                import pytest

                pytest.skip(message)
            print(message)
            return

        total = len(foods)
        found = 0
        not_found = 0

        for idx, food in enumerate(foods, 1):
            brand_name = food.brand.name if food.brand else None
            print(f"\n[{idx}/{total}] Testing: '{food.name}'")
            if brand_name:
                print(f"  Brand: {brand_name}")

            image_url = search_off_for_image(food.name, brand_name)

            if image_url:
                found += 1
            else:
                not_found += 1

        print(f"\n{'='*80}")
        print(f"RESULTS:")
        print(f"  Total tested: {total}")
        print(f"  Images found: {found} ({found/total*100:.1f}%)")
        print(f"  Not found: {not_found} ({not_found/total*100:.1f}%)")
        print(f"{'='*80}\n")

def apply_off_images(limit=50, dry_run=True):
    """
    Actually update the database with OFF images
    """
    from app.extensions import db
    
    print(f"\n{'='*80}")
    print(f"APPLYING OpenFoodFacts Images to Database")
    print(f"Mode: {'DRY RUN (no changes)' if dry_run else 'LIVE (will update DB)'}")
    print(f"Limit: {limit} foods")
    print(f"{'='*80}\n")
    
    foods = Food.query.limit(limit).all()
    
    updated = 0
    skipped = 0
    
    for idx, food in enumerate(foods, 1):
        # Check if already has an image
        current_photo = None
        if food.media and isinstance(food.media, dict):
            current_photo = food.media.get('photo')
        
        if current_photo:
            print(f"[{idx}] SKIP: '{food.name}' (already has image)")
            skipped += 1
            continue
        
        brand_name = food.brand.name if food.brand else None
        print(f"\n[{idx}] Processing: '{food.name}'")
        
        image_url = search_off_for_image(food.name, brand_name)
        
        if image_url:
            if not dry_run:
                # Update the database
                media = food.media or {}
                media['photo'] = image_url
                food.media = media
                flag_modified(food, "media")
                print(f"  ✓ UPDATED in database")
            else:
                print(f"  ✓ Would update (dry run)")
            updated += 1
        else:
            print(f"  ✗ No image found")
    
    if not dry_run:
        db.session.commit()
        print(f"\n✓ Changes committed to database")
    
    print(f"\n{'='*80}")
    print(f"SUMMARY:")
    print(f"  Updated: {updated}")
    print(f"  Skipped (already had image): {skipped}")
    print(f"  Total processed: {idx}")
    print(f"{'='*80}\n")

if __name__ == "__main__":
    # First, run the test to see success rate
    test_off_images(limit=50)

    # Uncomment below to actually apply the changes
    # apply_off_images(limit=50, dry_run=False)


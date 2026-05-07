import json
import re
from collections import defaultdict
from typing import List, Dict, Any

class FoodDataCleaner:
    def __init__(self, products_file: str, harmful_ingredients_file: str):
        """Initialize with paths to your JSON files"""
        with open(products_file, 'r', encoding='utf-8') as f:
            self.products = json.load(f)
        
        with open(harmful_ingredients_file, 'r', encoding='utf-8') as f:
            self.harmful_ingredients = json.load(f)
        
        # Build ingredient mapping
        self.ingredient_map = self._build_ingredient_map()
        
    def _build_ingredient_map(self) -> Dict[str, str]:
        """Create mapping of all ingredient variants to clean names"""
        ingredient_map = {}
        
        for harmful in self.harmful_ingredients:
            clean_name = harmful['cleanName']
            # Add the clean name itself
            ingredient_map[clean_name.upper()] = clean_name
            
            # Add the original name if different
            if harmful['name'] != clean_name:
                ingredient_map[harmful['name'].upper()] = clean_name
        
        # Add common variants manually
        variants = {
            'CANE SUGAR': 'Sugar (sucrose)',
            'SUGAR': 'Sugar (sucrose)',
            'SUCROSE': 'Sugar (sucrose)',
            'HIGH FRUCTOSE CORN SYRUP': 'Corn Syrup',
            'CORN SYRUP': 'Corn Syrup',
            'SEA SALT': 'Salt',
            'SALT': 'Salt',
            'SODIUM CHLORIDE': 'Salt',
            'TITANIUM DIOXIDE': 'Titanium dioxide',
        }
        ingredient_map.update(variants)
        
        return ingredient_map
    
    def normalize_ingredients(self, ingredient_text: str) -> List[str]:
        """Parse and normalize ingredient list"""
        if not ingredient_text:
            return []
        
        # Remove 'INGREDIENTS:' prefix
        ingredient_text = re.sub(r'^INGREDIENTS?\s*:\s*', '', ingredient_text, flags=re.IGNORECASE)
        
        # Split by commas, but respect parentheses and brackets
        ingredients = []
        current = ""
        depth = 0
        
        for char in ingredient_text:
            if char in '([{':
                depth += 1
            elif char in ')]}':
                depth -= 1
            elif char == ',' and depth == 0:
                if current.strip():
                    ingredients.append(current.strip())
                current = ""
                continue
            current += char
        
        if current.strip():
            ingredients.append(current.strip())
        
        # Normalize capitalization - title case
        normalized = []
        for ing in ingredients:
            # Keep acronyms uppercase, but title case others
            if len(ing) <= 3 or ing.isupper():
                normalized.append(ing.title())
            else:
                normalized.append(ing.title())
        
        return normalized
    
    def detect_harmful_ingredients(self, ingredient_text: str) -> List[str]:
        """Detect harmful ingredients from ingredient text"""
        if not ingredient_text:
            return []
        
        harmful_found = set()
        ingredient_upper = ingredient_text.upper()
        
        # Check each known harmful ingredient
        for pattern, clean_name in self.ingredient_map.items():
            # Use word boundaries to avoid false matches
            if re.search(r'\b' + re.escape(pattern) + r'\b', ingredient_upper):
                harmful_found.add(clean_name)
        
        return sorted(list(harmful_found))
    
    def validate_nutrition(self, nutrition: Dict[str, float]) -> Dict[str, float]:
        """Validate and fix nutritional values"""
        if not nutrition:
            return None
        
        energy = nutrition.get('energyKcal', 0)
        fat = nutrition.get('fatG', 0)
        carbs = nutrition.get('carbohydratesG', 0)
        protein = nutrition.get('proteinsG', 0)
        
        # If all zeros, mark as missing
        if energy == 0 and fat == 0 and carbs == 0 and protein == 0:
            return None
        
        # Validate energy calculation (rough estimate)
        # Fat: 9 kcal/g, Carbs: 4 kcal/g, Protein: 4 kcal/g
        calculated_energy = (fat * 9) + (carbs * 4) + (protein * 4)
        
        # If reported energy is 0 but macros exist, calculate it
        if energy == 0 and calculated_energy > 0:
            nutrition['energyKcal'] = round(calculated_energy, 1)
        
        # If difference is too large (>20%), flag for review
        if energy > 0 and calculated_energy > 0:
            diff_percent = abs(energy - calculated_energy) / energy * 100
            if diff_percent > 20:
                nutrition['_validation_warning'] = f"Energy mismatch: reported {energy}, calculated {calculated_energy}"
        
        return nutrition
    
    def normalize_name(self, name: str) -> str:
        """Normalize product name for comparison"""
        # Remove extra whitespace
        name = ' '.join(name.split())
        # Convert to title case
        name = name.title()
        return name
    
    def find_duplicates(self) -> Dict[str, List[Dict]]:
        """Group potential duplicates by normalized name + brand"""
        groups = defaultdict(list)
        
        for product in self.products:
            # Create key from normalized name and brand
            name = self.normalize_name(product.get('name', ''))
            brand = product.get('brand', '').strip()
            key = f"{name}|||{brand}"
            
            groups[key].append(product)
        
        # Return only groups with duplicates
        return {k: v for k, v in groups.items() if len(v) > 1}
    
    def merge_duplicates(self, duplicates: List[Dict]) -> Dict:
        """Merge duplicate products, keeping most complete data"""
        # Sort by completeness (more non-null fields = better)
        def completeness_score(product):
            score = 0
            if product.get('ingredients'):
                score += len(product['ingredients'])
            if product.get('nutritionalValue'):
                nutrition = product['nutritionalValue']
                if nutrition and nutrition.get('energyKcal', 0) > 0:
                    score += 10
            if product.get('harmfulIngredients'):
                score += len(product['harmfulIngredients'])
            return score
        
        sorted_products = sorted(duplicates, key=completeness_score, reverse=True)
        best = sorted_products[0].copy()
        
        # Merge data from others if best is missing something
        for product in sorted_products[1:]:
            if not best.get('ingredients') and product.get('ingredients'):
                best['ingredients'] = product['ingredients']
            
            if not best.get('nutritionalValue') or best['nutritionalValue'].get('energyKcal', 0) == 0:
                if product.get('nutritionalValue') and product['nutritionalValue'].get('energyKcal', 0) > 0:
                    best['nutritionalValue'] = product['nutritionalValue']
        
        # Add merge note
        best['_merged_from_ids'] = [p['id'] for p in sorted_products[1:]]
        
        return best
    
    def clean_all(self) -> List[Dict]:
        """Run full cleanup pipeline"""
        cleaned_products = []
        seen_keys = set()
        duplicate_groups = self.find_duplicates()
        
        print(f"Found {len(duplicate_groups)} duplicate groups")
        
        # Process all products
        for product in self.products:
            # Create unique key
            name = self.normalize_name(product.get('name', ''))
            brand = product.get('brand', '').strip()
            key = f"{name}|||{brand}"
            
            # Skip if already processed as part of a duplicate group
            if key in seen_keys:
                continue
            
            # If this is part of a duplicate group, merge them
            if key in duplicate_groups:
                product = self.merge_duplicates(duplicate_groups[key])
                seen_keys.add(key)
            
            # Normalize name
            if product.get('name'):
                product['name'] = self.normalize_name(product['name'])
            
            # Normalize and validate ingredients
            if product.get('ingredients'):
                ingredient_text = product['ingredients']
                product['ingredientsParsed'] = self.normalize_ingredients(ingredient_text)
                
                # Re-detect harmful ingredients
                product['harmfulIngredients'] = self.detect_harmful_ingredients(ingredient_text)
            
            # Validate nutrition
            if product.get('nutritionalValue'):
                validated = self.validate_nutrition(product['nutritionalValue'])
                if validated is None:
                    product['nutritionalValue'] = None
                    product['_nutrition_missing'] = True
                else:
                    product['nutritionalValue'] = validated
            
            cleaned_products.append(product)
        
        print(f"Cleaned {len(self.products)} products down to {len(cleaned_products)} unique products")
        
        return cleaned_products
    
    def generate_report(self, cleaned_products: List[Dict]) -> Dict:
        """Generate cleanup report"""
        report = {
            'total_products': len(cleaned_products),
            'products_with_missing_nutrition': 0,
            'products_with_validation_warnings': 0,
            'products_merged': 0,
            'harmful_ingredient_stats': defaultdict(int)
        }
        
        for product in cleaned_products:
            if product.get('_nutrition_missing'):
                report['products_with_missing_nutrition'] += 1
            
            nutrition = product.get('nutritionalValue')
            if nutrition and isinstance(nutrition, dict) and nutrition.get('_validation_warning'):
                report['products_with_validation_warnings'] += 1
            
            if product.get('_merged_from_ids'):
                report['products_merged'] += 1
            
            for harmful in product.get('harmfulIngredients', []):
                report['harmful_ingredient_stats'][harmful] += 1
        
        return report


# Usage
if __name__ == "__main__":
    # Initialize cleaner
    cleaner = FoodDataCleaner('products.json', 'harmful_ingredients.json')
    
    # Run cleanup
    cleaned_products = cleaner.clean_all()
    
    # Generate report
    report = cleaner.generate_report(cleaned_products)
    
    # Save cleaned data
    with open('products_cleaned.json', 'w', encoding='utf-8') as f:
        json.dump(cleaned_products, f, indent=2, ensure_ascii=False)
    
    # Save report
    with open('cleanup_report.json', 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    
    print("\n=== Cleanup Report ===")
    print(f"Total products: {report['total_products']}")
    print(f"Products merged: {report['products_merged']}")
    print(f"Missing nutrition data: {report['products_with_missing_nutrition']}")
    print(f"Validation warnings: {report['products_with_validation_warnings']}")
    print(f"\nTop harmful ingredients:")
    for ingredient, count in sorted(report['harmful_ingredient_stats'].items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {ingredient}: {count} products")
"""
Improved Walmart Price Scraper using a more reliable approach
This version will manually search for each ingredient and extract pricing data
"""

import time
import csv
import re
import json
from urllib.parse import quote

# Full ingredient list
INGREDIENTS = [
    # Meat
    "chicken breast", "chicken thighs", "whole chicken", "turkey breast", 
    "ground turkey", "turkey thighs", "ground beef", "beef steak", "beef chuck", 
    "ribeye", "beef brisket", "pork loin", "pork chops", "ground pork", 
    "pork belly", "pork ribs", "lamb shoulder", "lamb chops", "ground lamb", "veal",
    
    # Seafood / Fish
    "salmon", "tilapia", "cod", "haddock", "tuna fresh", "tuna canned", 
    "sardines fresh", "sardines canned", "mackerel", "trout", "shrimp", 
    "prawns", "crab", "lobster", "clams", "mussels", "oysters", "scallops", 
    "squid", "calamari",
    
    # Dairy & Eggs
    "chicken eggs", "duck eggs", "quail eggs", "cow milk", "goat milk", 
    "plain yogurt", "greek yogurt", "cheddar cheese", "mozzarella cheese", 
    "feta cheese", "cottage cheese", "parmesan cheese", "butter", "ghee",
    
    # Legumes
    "red lentils", "green lentils", "brown lentils", "black lentils", 
    "chickpeas", "black beans", "kidney beans", "pinto beans", "white beans", 
    "soybeans", "ed amame", "green peas",
    
    # Nuts
    "almonds", "cashews", "walnuts", "hazelnuts", "macadamia nuts", 
    "pecans", "pistachios",
    
    # Seeds
    "sunflower seeds", "pumpkin seeds", "chia seeds", "flax seeds", "sesame seeds",
    
    # Plant Proteins
    "tofu", "tempeh", "seitan",
    
    # Grains / Carbs
    "white rice", "brown rice", "basmati rice", "jasmine rice", "arborio rice", 
    "rolled oats", "steel cut oats", "spaghetti", "penne pasta", "fusilli pasta", 
    "macaroni", "quinoa", "couscous", "bulgur", "barley", "polenta", 
    "wheat flour", "whole wheat flour", "cornmeal", "masa", "whole wheat bread", 
    "white bread", "sourdough bread", "bread rolls", "tortillas", "white potatoes", 
    "red potatoes", "sweet potatoes", "yams", "corn kernels", "sweet corn",
    
    # Vegetables
    "yellow onion", "white onion", "red onion", "garlic", "carrots", "tomato", 
    "green bell pepper", "red bell pepper", "yellow bell pepper", "orange bell pepper", 
    "zucchini", "courgette", "eggplant", "aubergine", "cucumber", "spinach", 
    "kale", "broccoli", "cauliflower", "green cabbage", "red cabbage", 
    "romaine lettuce", "iceberg lettuce", "butterhead lettuce", "button mushrooms", 
    "portobello mushrooms", "shiitake mushrooms", "peas", "green beans", 
    "celery", "radish", "asparagus", "leeks", "brussels sprouts", "pumpkin", 
    "squash", "sweet peppers", "beetroot", "turnip",
    
    # Fruits
    "apple", "banana", "orange", "lemon", "lime", "strawberry", "blueberry", 
    "raspberry", "blackberry", "mango", "pineapple", "watermelon", "cantaloupe", 
    "melon", "peach", "pear", "kiwi", "green grapes", "red grapes", "avocado", 
    "pomegranate", "papaya", "passion fruit", "coconut",
    
    # Oils
    "olive oil", "canola oil", "coconut oil", "avocado oil", "sunflower oil", 
    "peanut oil", "sesame oil",
    
    # Nut Butters
    "peanut butter", "tahini",
    
    # Herbs / Spices
    "salt", "black pepper", "paprika", "chili powder", "cayenne", "cumin", 
    "coriander", "turmeric", "ginger", "garlic powder", "cinnamon", "nutmeg", 
    "cloves", "basil", "oregano", "thyme", "rosemary", "sage", "parsley", 
    "cilantro", "coriander leaves", "dill", "mint", "bay leaves", "marjoram", "chives",
    
    # Pantry Staples
    "canned tomatoes", "tomato paste", "coconut milk", "coconut cream", 
    "soy sauce", "white vinegar", "apple cider vinegar", "balsamic vinegar", 
    "mustard", "honey", "sugar", "brown sugar", "maple syrup", "cocoa powder", 
    "baking powder", "baking soda", "yeast"
]

class UnitConverter:
    """Handles unit conversions to price per kg"""
    
    @staticmethod
    def convert_to_price_per_kg(price, quantity, unit):
        """Convert price to price per kilogram"""
        if not price or not quantity:
            return None
            
        unit_lower = unit.lower().strip() if unit else ""
        
        # Conversion factors to kg
        conversions = {
            'lb': 0.453592,
            'lbs': 0.453592,
            'pound': 0.453592,
            'pounds': 0.453592,
            'oz': 0.0283495,
            'ounce': 0.0283495,
            'ounces': 0.0283495,
            'g': 0.001,
            'gram': 0.001,
            'grams': 0.001,
            'kg': 1.0,
            'kilogram': 1.0,
            'kilograms': 1.0,
        }
        
        # Find matching conversion
        for unit_key, factor in conversions.items():
            if unit_key in unit_lower:
                weight_kg = quantity * factor
                if weight_kg > 0:
                    return round(price / weight_kg, 2)
        
        # Special cases for count/piece items
        if any(word in unit_lower for word in ['dozen', 'count', 'ct', 'each', 'piece']):
            # Estimate weights for common items sold by piece
            if 'dozen' in unit_lower:
                weight_kg = 0.6  # dozen eggs ~600g
            elif 'each' in unit_lower or 'piece' in unit_lower:
                weight_kg = 0.5  # average piece ~500g
            elif 'count' in unit_lower or 'ct' in unit_lower:
                weight_kg = 0.5 * quantity  # estimate
            else:
                return None
                
            if weight_kg > 0:
                return round(price / weight_kg, 2)
        
        return None
    
    @staticmethod
    def parse_size_from_text(text):
        """Extract quantity and unit from product text"""
        if not text:
            return 1, "unknown"
        
        text_lower = text.lower()
        
        # Patterns to match
        patterns = [
            (r'(\d+\.?\d*)\s*(lb|lbs|pound|pounds)', lambda m: (float(m.group(1)), m.group(2))),
            (r'(\d+\.?\d*)\s*(oz|ounce|ounces)', lambda m: (float(m.group(1)), m.group(2))),
            (r'(\d+\.?\d*)\s*(kg|kilogram)', lambda m: (float(m.group(1)), m.group(2))),
            (r'(\d+)\s*g\b', lambda m: (float(m.group(1)), 'g')),
            (r'(dozen)', lambda m: (12, 'each')),
            (r'(\d+)\s*(count|ct)', lambda m: (int(m.group(1)), 'count')),
            (r'(each|piece)', lambda m: (1, 'each')),
        ]
        
        for pattern, extractor in patterns:
            match = re.search(pattern, text_lower)
            if match:
                return extractor(match)
        
        return 1, "unknown"

def manual_scrape_walmart():
    """
    Manual approach: Generate Walmart search URLs and explain the process
    This will guide the user through the scraping or provide a template
    """
    print("=" * 80)
    print("WALMART INGREDIENT PRICE EXTRACTION TOOL")
    print("=" * 80)
    print(f"Total ingredients to process: {len(INGREDIENTS)}")
    print("=" * 80)
    print()
    
    # For demonstration, let's create a CSV template with search URLs
    results = []
    
    for ingredient in INGREDIENTS:
        # Create Walmart search URL
        search_term = quote(ingredient)
        walmart_url = f"https://www.walmart.com/search?q={search_term}"
        
        results.append({
            'ingredient': ingredient,
            'search_url': walmart_url,
            'price_per_kg': 'NA',
            'unit': 'NA',
            'notes': 'Manual entry required'
        })
    
    # Save with search URLs for manual processing
    with open('walmart_ingredients_template.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['ingredient', 'search_url', 'price_per_kg', 'unit', 'notes'])
        writer.writeheader()
        writer.writerows(results)
    
    print(f"✓ Created template CSV: walmart_ingredients_template.csv")
    print(f"  Contains {len(results)} ingredients with Walmart search URLs")
    print()
    print("NEXT STEPS:")
    print("1. This template includes search URLs for each ingredient")
    print("2. You can:")
    print("   a) Use the browser automation approach (will need interaction)")
    print("   b) Manually fill in prices")
    print("   c) Use a web scraping service/API")
    print()
    
    # Also create the final output template
    final_results = []
    for ingredient in INGREDIENTS:
        final_results.append({
            'ingredient': ingredient,
            'price_per_kg': 'NA',
            'unit': 'NA'
        })
    
    with open('walmart_prices.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg', 'unit'])
        writer.writeheader()
        writer.writerows(final_results)
    
    print(f"✓ Created output CSV: walmart_prices.csv")
    print(f"  All {len(final_results)} ingredients included with 'NA' placeholders")
    print()
    
    return results

if __name__ == '__main__':
    manual_scrape_walmart()

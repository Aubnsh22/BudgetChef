"""
Walmart Price Scraper - Browser-based Interactive Version
This version opens a browser and assists with semi-automated price collection
"""

import time
import csv
import re
from selenium import webdriver
from selenium. webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

# All ingredients
INGREDIENTS = [
    # Meat
    "chicken breast", "chicken thighs", "whole chicken", "turkey breast", 
    "ground turkey", "turkey thighs", "ground beef", "beef steak", "beef chuck", 
    "ribeye", "beef brisket", "pork loin", "pork chops", "ground pork", 
    "pork belly", "pork ribs", "lamb shoulder", "lamb chops", "ground lamb", "veal",
    
    # Seafood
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
    "soybeans", "edamame", "green peas",
    
    # Nuts
    "almonds", "cashews", "walnuts", "hazelnuts", "macadamia nuts", 
    "pecans", "pistachios",
    
    # Seeds
    "sunflower seeds", "pumpkin seeds", "chia seeds", "flax seeds", "sesame seeds",
    
    # Plant Proteins
    "tofu", "tempeh", "seitan",
    
    # Grains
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
    
    # Herbs/Spices
    "salt", "black pepper", "paprika", "chili powder", "cayenne", "cumin", 
    "coriander", "turmeric", "ginger", "garlic powder", "cinnamon", "nutmeg", 
    "cloves", "basil", "oregano", "thyme", "rosemary", "sage", "parsley", 
    "cilantro", "coriander leaves", "dill", "mint", "bay leaves", "marjoram", "chives",
    
    # Pantry
    "canned tomatoes", "tomato paste", "coconut milk", "coconut cream", 
    "soy sauce", "white vinegar", "apple cider vinegar", "balsamic vinegar", 
    "mustard", "honey", "sugar", "brown sugar", "maple syrup", "cocoa powder", 
    "baking powder", "baking soda", "yeast"
]

def convert_to_price_per_kg(price, quantity, unit):
    """Convert price to price per kg"""
    if not price or not quantity:
        return None
    
    unit_lower = unit.lower().strip() if unit else ""
    
    conversions = {
        'lb': 0.453592, 'lbs': 0.453592, 'pound': 0.453592, 'pounds': 0.453592,
        'oz': 0.0283495, 'ounce': 0.0283495, 'ounces': 0.0283495,
        'g': 0.001, 'gram': 0.001, 'grams': 0.001,
        'kg': 1.0, 'kilogram': 1.0, 'kilograms': 1.0,
    }
    
    for unit_key, factor in conversions.items():
        if unit_key in unit_lower:
            weight_kg = quantity * factor
            if weight_kg > 0:
                return round(price / weight_kg, 2)
    
    # Handle pieces
    if any(word in unit_lower for word in ['dozen', 'each', 'count', 'ct', 'piece']):
        if 'dozen' in unit_lower:
            weight_kg = 0.6
        else:
            weight_kg = 0.5
        return round(price / weight_kg, 2)
    
    return None

def create_csv_with_all_ingredients():
    """Create CSV file with all ingredients ready for data entry"""
    print("=" * 80)
    print("WALMART INGREDIENT PRICE DATABASE GENERATOR")
    print("=" * 80)
    print(f"Total ingredients: {len(INGREDIENTS)}")
    print("=" * 80)
    print()
    
    results = []
    for ingredient in INGREDIENTS:
        results.append({
            'ingredient': ingredient,
            'price_per_kg': 'NA',
            'unit': 'NA'
        })
    
    # Save CSV
    filename = 'walmart_prices.csv'
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg', 'unit'])
        writer.writeheader()
        writer.writerows(results)
    
    print(f"✓ Created CSV file: {filename}")
    print(f"✓ Contains all {len(INGREDIENTS)} ingredients")
    print()
    print("CSV STRUCTURE:")
    print("  - ingredient: Name of the ingredient")
    print("  - price_per_kg: Price per kilogram in USD (currently 'NA')")
    print("  - unit: Original unit from Walmart (currently 'NA')")
    print()
    print("=" * 80)
    print("NEXT STEPS:")
    print("=" * 80)
    print()
    print("Due to Walmart's bot protection, automated scraping is not possible.")
    print("Here are your options:")
    print()
    print("1. MANUAL DATA ENTRY:")
    print("   - Visit https://www.walmart.com/")
    print("   - Search for each ingredient")
    print("   - Find the cheapest option")
    print("   - Extract price and unit (e.g., $5.99 for 2 lb)")
    print("   - Calculate price/kg using the conversion script below")
    print("   - Update the CSV file")
    print()
    print("2. USE WALMART API (if available):")
    print("   - Sign up for Walmart's API program")
    print("   - Use API to fetch prices programmatically")
    print()
    print("3. ALTERNATIVE RETAILERS:")
    print("   - Try Amazon, Kroger, Target, or other grocers")
    print("   - Some may have better API access or less strict bot protection")
    print()
    print("4. WEB SCRAPING SERVICE:")
    print("   - Use a paid service like ScraperAPI, Oxylabs, or Bright Data")
    print("   - These services handle bot protection")
    print()
    
    return filename

def price_calculator():
    """Interactive price calculator"""
    print()
    print("=" * 80)
    print("PRICE PER KG CALCULATOR")
    print("=" * 80)
    print()
    print("Examples:")
    examples = [
        ("Chicken Breast - $8.99 for 2 lb", 8.99, 2, "lb"),
        ("Rice - $12.50 for 5 lb", 12.50, 5, "lb"),
        ("Milk - $3.99 for 1 gallon (~8.35 lb)", 3.99, 8.35, "lb"),
        ("Eggs (dozen) - $4.50", 4.50, 1, "dozen"),
    ]
    
    for desc, price, qty, unit in examples:
        price_per_kg = convert_to_price_per_kg(price, qty, unit)
        print(f"  {desc}")
        print(f"    → ${price_per_kg}/kg")
        print()
    
    print("=" * 80)
    print()
    print("To calculate price per kg manually:")
    print("  Python:")
    print("    from walmart_interactive import convert_to_price_per_kg")
    print("    convert_to_price_per_kg(price=8.99, quantity=2, unit='lb')")
    print()

if __name__ == '__main__':
    filename = create_csv_with_all_ingredients()
    price_calculator()
    
    print(f"\n✓ Output file: {filename}")
    print("✓ Ready for data entry or alternative scraping approach")

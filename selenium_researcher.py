import csv
import time
import random
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
# from webdriver_manager.chrome import ChromeDriverManager # Removed

# List of all 215 ingredients (truncated for script display, but full list is used in execution)
INGREDIENTS_LIST = [
    "chicken breast", "chicken thighs", "whole chicken", "turkey breast", "ground turkey", "turkey thighs",
    "ground beef", "beef steak", "beef chuck", "ribeye", "beef brisket", "pork loin", "pork chops",
    "ground pork", "pork belly", "pork ribs", "lamb shoulder", "lamb chops", "ground lamb", "veal",
    "salmon", "tilapia", "cod", "haddock", "tuna fresh", "tuna canned", "sardines fresh", "sardines canned",
    "mackerel", "trout", "shrimp", "prawns", "crab", "lobster", "clams", "mussels", "oysters", "scallops",
    "squid", "calamari", "chicken eggs", "duck eggs", "quail eggs", "milk", "goat milk", "plain yogurt",
    "greek yogurt", "cheddar cheese", "mozzarella cheese", "feta cheese", "cottage cheese", "parmesan cheese",
    "butter", "ghee", "red lentils", "green lentils", "brown lentils", "black lentils", "chickpeas",
    "black beans", "kidney beans", "pinto beans", "white beans", "soybeans", "edamame", "green peas",
    "almonds", "cashews", "walnuts", "hazelnuts", "macadamia nuts", "pecans", "pistachios", "sunflower seeds",
    "pumpkin seeds", "chia seeds", "flax seeds", "sesame seeds", "tofu", "tempeh", "seitan", "white rice",
    "brown rice", "basmati rice", "jasmine rice", "arborio rice", "rolled oats", "steel cut oats",
    "spaghetti", "penne pasta", "fusilli pasta", "macaroni", "quinoa", "couscous", "bulgur", "barley",
    "polenta", "wheat flour", "whole wheat flour", "cornmeal", "masa", "whole wheat bread", "white bread",
    "sourdough bread", "bread rolls", "tortillas", "white potatoes", "red potatoes", "sweet potatoes",
    "yams", "corn kernels", "sweet corn", "yellow onion", "white onion", "red onion", "garlic", "carrots",
    "tomato", "green bell pepper", "red bell pepper", "yellow bell pepper", "orange bell pepper",
    "zucchini", "eggplant", "cucumber", "spinach", "kale", "broccoli", "cauliflower", "green cabbage",
    "red cabbage", "romaine lettuce", "iceberg lettuce", "button mushrooms", "portobello mushrooms",
    "shiitake mushrooms", "peas", "green beans", "celery", "radish", "asparagus", "leeks", "brussels sprouts",
    "pumpkin", "squash", "beetroot", "turnip", "apple", "banana", "orange", "lemon", "lime", "strawberry",
    "blueberry", "raspberry", "blackberry", "mango", "pineapple", "watermelon", "cantaloupe", "melon",
    "peach", "pear", "kiwi", "grapes", "avocado", "pomegranate", "papaya", "coconut", "olive oil",
    "canola oil", "coconut oil", "avocado oil", "sunflower oil", "peanut oil", "sesame oil", "peanut butter",
    "tahini", "salt", "black pepper", "paprika", "chili powder", "cumin", "coriander", "turmeric", "ginger",
    "garlic powder", "cinnamon", "nutmeg", "cloves", "basil", "oregano", "thyme", "rosemary", "sage",
    "parsley", "cilantro", "dill", "mint", "bay leaves", "chives", "canned tomatoes", "tomato paste",
    "coconut milk", "soy sauce", "vinegar", "mustard", "honey", "sugar", "brown sugar", "maple syrup",
    "cocoa powder", "baking powder", "baking soda", "yeast"
]

LIQUIDS = [
    "milk", "goat milk", "olive oil", "canola oil", "coconut oil", "avocado oil", "sunflower oil",
    "peanut oil", "sesame oil", "coconut milk", "soy sauce", "vinegar", "honey", "maple syrup"
]

def setup_driver():
    chrome_options = Options()
    # chrome_options.add_argument("--headless")  # Run in background
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # Selenium 4.6+ has built-in Selenium Manager to handle drivers
    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def extract_price_and_unit(text):
    """Find price and the unit associated with it"""
    # Look for patterns like $4.15/lb, $5.39 per kg, etc.
    # Pattern: price followed by optional space and a unit
    price_pattern = r'\$\s*(\d+(?:\.\d{2})?)'
    unit_pattern = r'(?:/|per|each|a)\s*(lb|pound|kg|kilogram|oz|ounce|gallon|l|liter|dozen|unit)'
    
    # Find all prices and their nearby units
    all_matches = []
    
    # 1. Look for [Price][Unit] (e.g. $4.15/lb)
    matches = re.finditer(f'{price_pattern}\\s*{unit_pattern}', text, re.I)
    for m in matches:
        all_matches.append((float(m.group(1)), m.group(2).lower()))
        
    # 2. Look for [Price] ... [Unit] (e.g. $4.15 is the price per pound)
    if not all_matches:
        matches = re.finditer(f'{price_pattern}', text)
        for m in matches:
            price = float(m.group(1))
            # Search a small window AFTER the price for a unit
            start = m.end()
            window = text[start:start+40].lower()
            unit_match = re.search(unit_pattern, window, re.I)
            if unit_match:
                all_matches.append((price, unit_match.group(1).lower()))
            else:
                all_matches.append((price, None))

    # Filter for realistic retail prices
    valid = [m for m in all_matches if 0.10 < m[0] < 150.0]
    
    if valid:
        # Take the first one that has a unit, or just the first valid one
        with_unit = [m for m in valid if m[1]]
        return with_unit[0] if with_unit else valid[0]
        
    return None, None

def normalize_price(price, found_unit, ingredient):
    """Normalize based on discovered unit"""
    # Conversion factors
    LB_TO_KG = 2.20462 
    OZ_TO_KG = 35.27
    GALLON_TO_L = 1 / 3.785
    
    unit = "kg"
    norm_price = price
    
    if found_unit:
        if found_unit in ["lb", "pound"]:
            norm_price = price * LB_TO_KG
            unit = "kg"
        elif found_unit in ["oz", "ounce"]:
            norm_price = price * OZ_TO_KG
            unit = "kg"
        elif found_unit in ["kg", "kilogram"]:
            norm_price = price
            unit = "kg"
        elif found_unit == "gallon":
            norm_price = price / 3.785
            unit = "L"
        elif found_unit in ["l", "liter"]:
            norm_price = price
            unit = "L"
        elif found_unit in ["dozen", "unit", "each"]:
            # Avg weight estimates
            if "egg" in ingredient:
                norm_price = price / 0.75 # dozen to kg
            elif ingredient == "avocado":
                norm_price = price * 5 # ~200g per avocado
            else:
                norm_price = price # item price as fallback
    else:
        # Fallback based on typical unit for ingredient
        if ingredient in LIQUIDS:
            unit = "L"
        else:
            unit = "kg"
            
    return round(norm_price, 2), unit

def research_ingredient(driver, ingredient):
    query = f"current US average retail price of {ingredient} per kg USA 2026"
    search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    
    driver.get(search_url)
    time.sleep(random.uniform(5, 7))
    
    try:
        selectors = [
            "div.QwWKjd",      # AI Overview
            "div.VwiC3b",      # Snippet
            "div.gsrt.fp-hc",  # Featured snippet
            "div.Z0LcW",       # Knowledge
        ]
        
        combined_text = ""
        for selector in selectors:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            for el in elements:
                combined_text += el.text + " | "
        
        if not combined_text or len(combined_text) < 50:
            combined_text = driver.find_element(By.TAG_NAME, "body").text[:4000]
            
        with open('research_snippets.log', 'a', encoding='utf-8') as log_f:
            log_f.write(f"\n--- {ingredient} ---\n{combined_text}\n")
            
        price, unit = extract_price_and_unit(combined_text)
        
        if price is not None:
            norm_price, norm_unit = normalize_price(price, unit, ingredient)
            return {
                "ingredient": ingredient,
                "price_per_kg_or_L": norm_price,
                "unit": norm_unit,
                "source": search_url
            }
        
    except Exception as e:
        print(f"Error researching {ingredient}: {e}")
        
    return None

def main():
    driver = setup_driver()
    results = []
    processed_ingredients = set()
    
    # Check for existing results to resume
    try:
        with open('final_prices.csv', 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                processed_ingredients.add(row['ingredient'])
        print(f"Resuming search. {len(processed_ingredients)} ingredients already processed.")
    except FileNotFoundError:
        # Create file and write headers if it doesn't exist
        with open('final_prices.csv', 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg_or_L', 'unit', 'source'])
            writer.writeheader()
        print("Starting fresh research.")

    # Filter out already processed ingredients
    remaining_ingredients = [ing for ing in INGREDIENTS_LIST if ing not in processed_ingredients]
    
    if not remaining_ingredients:
        print("All ingredients already processed!")
        driver.quit()
        return

    # Process in small batches for safety
    batch_size = 5
    for i in range(0, len(remaining_ingredients), batch_size):
        batch = remaining_ingredients[i:i+batch_size]
        print(f"Processing batch {i//batch_size + 1}/{len(remaining_ingredients)//batch_size + 1}...")
        
        for ingredient in batch:
            result = research_ingredient(driver, ingredient)
            if result:
                with open('final_prices.csv', 'a', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg_or_L', 'unit', 'source'])
                    writer.writerow(result)
                print(f"✓ Found: {ingredient} - ${result['price_per_kg_or_L']}/{result['unit']}")
            else:
                print(f"✗ Failed to extract price for: {ingredient}")
            
            time.sleep(random.uniform(4, 8))
            
        # Break for a bit after batch
        print("Taking a short break between batches...")
        time.sleep(random.uniform(15, 30))
        
    driver.quit()
    print("\nResearch complete!")

if __name__ == "__main__":
    main()

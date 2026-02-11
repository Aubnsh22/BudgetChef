"""
Walmart Price Scraper for Meal Planning Ingredients
Scrapes Walmart.com for ingredient prices and normalizes them to price per kg
"""

import time
import csv
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# Comprehensive ingredient list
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
    
    # Other Animal Proteins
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
    
    # Other Plant Proteins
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
    
    # Fats / Oils
    "olive oil", "canola oil", "coconut oil", "avocado oil", "sunflower oil", 
    "peanut oil", "sesame oil",
    
    # Nuts / Nut Products (for cooking)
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
    """Handles conversion of various units to price per kg"""
    
    @staticmethod
    def convert_to_kg(price, quantity, unit):
        """
        Convert price to price per kg
        Returns (price_per_kg, original_unit)
        """
        unit_lower = unit.lower().strip()
        
        # Handle different unit formats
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
        
        # Check if unit is in conversions
        for key, factor in conversions.items():
            if key in unit_lower:
                kg_amount = quantity * factor
                return price / kg_amount if kg_amount > 0 else None
        
        # Special handling for items sold by piece/count
        # Estimate average weights for common items
        piece_weights = {
            'egg': 0.05,  # ~50g per egg
            'chicken': 1.5,  # whole chicken ~1.5kg
            'dozen': 0.6,  # dozen eggs ~600g
        }
        
        for item, weight_kg in piece_weights.items():
            if item in unit_lower:
                total_kg = quantity * weight_kg
                return price / total_kg if total_kg > 0 else None
        
        # If unit contains numbers, try to extract weight
        weight_match = re.search(r'(\d+\.?\d*)\s*(lb|oz|g|kg)', unit_lower)
        if weight_match:
            amount = float(weight_match.group(1))
            unit_type = weight_match.group(2)
            if unit_type in conversions:
                kg_amount = amount * conversions[unit_type]
                return price / kg_amount if kg_amount > 0 else None
        
        return None

class WalmartScraper:
    """Scrapes Walmart.com for ingredient prices"""
    
    def __init__(self):
        self.driver = None
        self.results = []
        
    def setup_driver(self):
        """Initialize Chrome driver with options"""
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        # Uncomment to run headless (faster but can't see what's happening)
        # options.add_argument('--headless')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
    def search_ingredient(self, ingredient):
        """
        Search for an ingredient on Walmart and get the cheapest price
        Returns: (price_per_kg, original_unit, product_name)
        """
        try:
            print(f"\nSearching for: {ingredient}")
            
            # Navigate to Walmart
            self.driver.get("https://www.walmart.com/")
            time.sleep(2)
            
            # Find search box and search for ingredient
            try:
                search_box = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='search']"))
                )
                search_box.clear()
                search_box.send_keys(ingredient)
                search_box.send_keys(Keys.RETURN)
                time.sleep(3)
            except TimeoutException:
                print(f"  ❌ Search box not found for {ingredient}")
                return None, None, None
            
            # Wait for results to load
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "[data-item-id]"))
                )
            except TimeoutException:
                print(f"  ❌ No results found for {ingredient}")
                return None, None, None
            
            # Extract product listings
            products = []
            try:
                # Find all product items
                product_elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-item-id]")
                
                for elem in product_elements[:10]:  # Check first 10 results
                    try:
                        # Extract price
                        price_elem = elem.find_element(By.CSS_SELECTOR, "[data-automation-id='product-price']")
                        price_text = price_elem.text
                        
                        # Parse price (remove $ and convert to float)
                        price_match = re.search(r'\$?(\d+\.?\d*)', price_text)
                        if not price_match:
                            continue
                        price = float(price_match.group(1))
                        
                        # Extract product name
                        name_elem = elem.find_element(By.CSS_SELECTOR, "[data-automation-id='product-title']")
                        product_name = name_elem.text
                        
                        # Try to extract unit information from product name or description
                        unit = self._extract_unit(product_name)
                        
                        if unit:
                            products.append({
                                'name': product_name,
                                'price': price,
                                'unit': unit
                            })
                    except (NoSuchElementException, ValueError) as e:
                        continue
                
            except Exception as e:
                print(f"  ❌ Error extracting products: {e}")
                return None, None, None
            
            if not products:
                print(f"  ❌ No valid products found for {ingredient}")
                return None, None, None
            
            # Find cheapest option based on price per kg
            cheapest = None
            cheapest_price_per_kg = float('inf')
            
            for product in products:
                # Parse quantity and unit
                quantity, unit = self._parse_quantity_unit(product['unit'])
                
                # Convert to price per kg
                converter = UnitConverter()
                price_per_kg = converter.convert_to_kg(product['price'], quantity, unit)
                
                if price_per_kg and price_per_kg < cheapest_price_per_kg:
                    cheapest_price_per_kg = price_per_kg
                    cheapest = {
                        'name': product['name'],
                        'price_per_kg': round(price_per_kg, 2),
                        'original_unit': product['unit']
                    }
            
            if cheapest:
                print(f"  ✓ Found: ${cheapest['price_per_kg']}/kg ({cheapest['original_unit']})")
                return cheapest['price_per_kg'], cheapest['original_unit'], cheapest['name']
            else:
                print(f"  ❌ Could not convert units for {ingredient}")
                return None, None, None
                
        except Exception as e:
            print(f"  ❌ Error searching {ingredient}: {e}")
            return None, None, None
    
    def _extract_unit(self, text):
        """Extract unit information from product text"""
        # Common patterns: "5 lb", "16 oz", "1 kg", "500g", "dozen"
        patterns = [
            r'(\d+\.?\d*)\s*(lb|lbs|pound|pounds)',
            r'(\d+\.?\d*)\s*(oz|ounce|ounces)',
            r'(\d+\.?\d*)\s*(kg|kilogram|kilograms)',
            r'(\d+\.?\d*)\s*(g|gram|grams)',
            r'(dozen|each|count)',
        ]
        
        text_lower = text.lower()
        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                return match.group(0)
        
        return None
    
    def _parse_quantity_unit(self, unit_text):
        """Parse quantity and unit from text like '5 lb' -> (5, 'lb')"""
        if not unit_text:
            return 1, "unknown"
        
        # Extract number if present
        num_match = re.search(r'(\d+\.?\d*)', unit_text)
        quantity = float(num_match.group(1)) if num_match else 1
        
        # Extract unit name
        unit = re.sub(r'\d+\.?\d*\s*', '', unit_text).strip()
        
        return quantity, unit if unit else unit_text
    
    def scrape_all_ingredients(self):
        """Scrape prices for all ingredients"""
        print("=" * 60)
        print("WALMART INGREDIENT PRICE SCRAPER")
        print("=" * 60)
        print(f"Total ingredients to scrape: {len(INGREDIENTS)}")
        print("This may take 30-60 minutes...")
        print("=" * 60)
        
        self.setup_driver()
        
        for i, ingredient in enumerate(INGREDIENTS, 1):
            print(f"\n[{i}/{len(INGREDIENTS)}] Processing: {ingredient}")
            
            price_per_kg, unit, product_name = self.search_ingredient(ingredient)
            
            self.results.append({
                'ingredient': ingredient,
                'price_per_kg': price_per_kg if price_per_kg else 'NA',
                'unit': unit if unit else 'NA',
                'product_name': product_name if product_name else 'NA'
            })
            
            # Delay between searches to avoid rate limiting
            time.sleep(3)
        
        self.driver.quit()
        print("\n" + "=" * 60)
        print("SCRAPING COMPLETE!")
        print("=" * 60)
    
    def save_to_csv(self, filename='walmart_prices.csv'):
        """Save results to CSV file"""
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg', 'unit'])
            writer.writeheader()
            
            for result in self.results:
                writer.writerow({
                    'ingredient': result['ingredient'],
                    'price_per_kg': result['price_per_kg'],
                    'unit': result['unit']
                })
        
        print(f"\n✓ Results saved to: {filename}")
        print(f"  Total ingredients: {len(self.results)}")
        found = sum(1 for r in self.results if r['price_per_kg'] != 'NA')
        print(f"  Prices found: {found}")
        print(f"  Not found: {len(self.results) - found}")

def main():
    scraper = WalmartScraper()
    scraper.scrape_all_ingredients()
    scraper.save_to_csv('walmart_prices.csv')

if __name__ == '__main__':
    main()

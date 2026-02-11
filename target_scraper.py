"""
Target.com Price Scraper for Cooking Ingredients
Filters for plain/natural forms suitable for cooking
"""

import time
import csv
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

# All 227 ingredients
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
    "chicken eggs", "duck eggs", "quail eggs", "milk", "goat milk", 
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
    "zucchini", "eggplant", "cucumber", "spinach", 
    "kale", "broccoli", "cauliflower", "green cabbage", "red cabbage", 
    "romaine lettuce", "iceberg lettuce", "button mushrooms", 
    "portobello mushrooms", "shiitake mushrooms", "peas", "green beans", 
    "celery", "radish", "asparagus", "leeks", "brussels sprouts", "pumpkin", 
    "squash", "beetroot", "turnip",
    
    # Fruits
    "apple", "banana", "orange", "lemon", "lime", "strawberry", "blueberry", 
    "raspberry", "blackberry", "mango", "pineapple", "watermelon", "cantaloupe", 
    "melon", "peach", "pear", "kiwi", "grapes", "avocado", 
    "pomegranate", "papaya", "coconut",
    
    # Oils
    "olive oil", "canola oil", "coconut oil", "avocado oil", "sunflower oil", 
    "peanut oil", "sesame oil",
    
    # Nut Butters
    "peanut butter", "tahini",
    
    # Herbs/Spices
    "salt", "black pepper", "paprika", "chili powder", "cumin", 
    "coriander", "turmeric", "ginger", "garlic powder", "cinnamon", "nutmeg", 
    "cloves", "basil", "oregano", "thyme", "rosemary", "sage", "parsley", 
    "cilantro", "dill", "mint", "bay leaves", "chives",
    
    # Pantry
    "canned tomatoes", "tomato paste", "coconut milk", 
    "soy sauce", "vinegar", "mustard", "honey", "sugar", "brown sugar", 
    "maple syrup", "cocoa powder", "baking powder", "baking soda", "yeast"
]

INCLUDE_KEYWORDS = ["fresh", "boneless", "skinless", "natural", "value pack", "organic", "plain", "unflavored", "raw"]
EXCLUDE_KEYWORDS = ["breaded", "nuggets", "tenders", "spicy", "fun", "kids", "frozen bites", "crispy", "seasoned", "marinated", "pre-cooked", "ready-to-eat"]

# Items naturally sold as singles
SINGLE_ITEMS = {
    "chicken eggs": 0.05, "duck eggs": 0.07, "quail eggs": 0.01,
    "avocado": 0.2, "lemon": 0.1, "lime": 0.08, "orange": 0.15,
    "apple": 0.15, "banana": 0.12, "pear": 0.15, "peach": 0.15,
    "mango": 0.35, "kiwi": 0.07, "pomegranate": 0.3
}

def convert_to_price_per_kg(price, quantity, unit, ingredient):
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
    
    # Handle single items
    if any(word in unit_lower for word in ['each', 'ea', 'count', 'ct']):
        if ingredient in SINGLE_ITEMS:
            weight_kg = SINGLE_ITEMS[ingredient] * quantity
            return round(price / weight_kg, 2)
        elif 'dozen' in unit_lower or 'eggs' in ingredient.lower():
            weight_kg = 0.6  # dozen eggs
            return round(price / weight_kg, 2)
    
    return None

def is_valid_product(product_text, ingredient):
    """Check if product matches cooking ingredient criteria"""
    text_lower = product_text.lower()
    
    # Exclude processed/non-cooking items
    for exclude in EXCLUDE_KEYWORDS:
        if exclude in text_lower:
            return False
    
    # For meat/protein, prefer fresh/plain
    if any(meat in ingredient.lower() for meat in ["chicken", "beef", "pork", "turkey", "lamb", "fish", "salmon", "shrimp"]):
        # Must have at least one include keyword OR be very plain
        has_good_keyword = any(kw in text_lower for kw in INCLUDE_KEYWORDS)
        if not has_good_keyword:
            # Check if it's too processed
            if any(bad in text_lower for bad in ["patties", "strips", "bites", "prepared"]):
                return False
    
    return True

class TargetScraper:
    def __init__(self):
        self.driver = None
        self.results = []
        
    def setup_driver(self):
        """Initialize Chrome driver"""
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
    def search_ingredient(self, ingredient):
        """Search Target for ingredient"""
        try:
            print(f"\nSearching: {ingredient}")
            
            # Build search URL
            search_term = ingredient.replace(' ', '+')
            url = f"https://www.target.com/s?searchTerm={search_term}"
            self.driver.get(url)
            time.sleep(4)
            
            # Wait for products
            try:
                WebDriverWait(self.driver, 12).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "[data-test='product-grid'], div[data-test*='product'], section[data-test]"))
                )
                time.sleep(2)
            except TimeoutException:
                print(f"  ❌ No products loaded")
                return None, None
            
            # Find products
            products = []
            selectors = [
                "div[data-test='product-card']",
                "div[data-test*='product']",
                "a[data-test='product-title']",
                "section div[class*='styles__StyledCol']"
            ]
            
            product_elements = []
            for selector in selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        product_elements = elements[:20]
                        break
                except:
                    continue
            
            if not product_elements:
                print(f"  ❌ No product elements found")
                return None, None
            
            # Extract product data
            for elem in product_elements:
                try:
                    text = elem.text
                    if not text or len(text) < 5:
                        continue
                    
                    # Check if valid cooking ingredient
                    if not is_valid_product(text, ingredient):
                        continue
                    
                    # Extract price
                    price_match = re.search(r'\$(\d+\.?\d*)', text)
                    if not price_match:
                        continue
                    price = float(price_match.group(1))
                    
                    # Extract unit
                    unit_patterns = [
                        r'(\d+\.?\d*)\s*(lb|oz|kg|g)\b',
                        r'(\d+)\s*(oz|lb)',
                        r'(each|ea|dozen)',
                        r'(\d+)\s*(ct|count)',
                        r'/\s*(lb|oz|each)'
                    ]
                    
                    quantity = 1
                    unit = "unknown"
                    unit_text = None
                    
                    for pattern in unit_patterns:
                        match = re.search(pattern, text, re.IGNORECASE)
                        if match:
                            if len(match.groups()) >= 2 and match.group(1).replace('.', '').isdigit():
                                quantity = float(match.group(1))
                                unit = match.group(2)
                            else:
                                unit = match.group(1) if match.group(1) else match.group(0)
                            unit_text = match.group(0)
                            break
                    
                    if not unit_text:
                        continue
                    
                    # Convert to price per kg
                    price_per_kg = convert_to_price_per_kg(price, quantity, unit, ingredient)
                    
                    if price_per_kg and price_per_kg < 1000:  # Sanity check
                        products.append({
                            'price': price,
                            'price_per_kg': price_per_kg,
                            'unit': unit_text,
                            'text': text[:150]
                        })
                
                except Exception as e:
                    continue
            
            if not products:
                print(f"  ❌ No valid products found")
                return None, None
            
            # Get cheapest
            cheapest = min(products, key=lambda x: x['price_per_kg'])
            print(f"  ✓ ${cheapest['price_per_kg']}/kg ({cheapest['unit']})")
            
            return cheapest['price_per_kg'], cheapest['unit']
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return None, None
    
    def scrape_all(self):
        """Scrape all ingredients"""
        print("=" * 80)
        print("TARGET.COM PRICE SCRAPER")
        print("=" * 80)
        print(f"Total ingredients: {len(INGREDIENTS)}")
        print("Filtering for plain/natural cooking ingredients")
        print("=" * 80)
        
        self.setup_driver()
        
        for i, ingredient in enumerate(INGREDIENTS, 1):
            print(f"[{i}/{len(INGREDIENTS)}] {ingredient}")
            
            price_per_kg, unit = self.search_ingredient(ingredient)
            
            self.results.append({
                'ingredient': ingredient,
                'price_per_kg': price_per_kg if price_per_kg else 'NA',
                'unit': unit if unit else 'NA',
                'source': 'target.com'
            })
            
            # Delay between searches
            time.sleep(3)
        
        self.driver.quit()
        
        print("\n" + "=" * 80)
        print("SCRAPING COMPLETE!")
        print("=" * 80)
    
    def save_csv(self, filename='target_prices.csv'):
        """Save results to CSV"""
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg', 'unit', 'source'])
            writer.writeheader()
            writer.writerows(self.results)
        
        found = sum(1 for r in self.results if r['price_per_kg'] != 'NA')
        print(f"\n✓ Saved to: {filename}")
        print(f"  Success: {found}/{len(self.results)} ({found/len(self.results)*100:.1f}%)")

if __name__ == '__main__':
    scraper = TargetScraper()
    scraper.scrape_all()
    scraper.save_csv()

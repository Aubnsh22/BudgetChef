"""
Instacart Price Scraper V2 - With longer wait times and better error handling
"""

import time
import csv
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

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
    if any(word in unit_lower for word in ['dozen', 'each', 'ea', 'count', 'ct']):
        if 'dozen' in unit_lower:
            weight_kg = 0.6
        else:
            weight_kg = 0.5 * quantity
        return round(price / weight_kg, 2)
    
    return None

class InstacartScraperV2:
    def __init__(self):
        self.driver = None
        self.results = []
        self.base_url = "https://www.instacart.com/store/safeway/s"
        
    def setup_driver(self):
        """Initialize Chrome driver with better stealth"""
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
    def search_ingredient(self, ingredient):
        """Search for ingredient with extended wait times"""
        try:
            print(f"\nSearching: {ingredient}")
            
            # Build search URL
            search_url = f"{self.base_url}?k={ingredient.replace(' ', '+')}"
            self.driver.get(search_url)
            
            # Longer wait for page load
            time.sleep(5)
            
            # Try multiple selectors sequentially
            product_elements = []
            selectors_to_try = [
                "[data-testid='product-card']",
                "div[class*='ProductCard']",
                ".e-1uc4pxl",
                "article",
                "div[itemtype='http://schema.org/Product']",
                "div[class*='product']"
            ]
            
            for selector in selectors_to_try:
                try:
                    WebDriverWait(self.driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                    )
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements and len(elements) > 0:
                        product_elements = elements[:15]
                        print(f"  Found {len(product_elements)} products with selector: {selector}")
                        break
                except:
                    continue
            
            if not product_elements:
                # Try getting page source as last resort
                page_text = self.driver.page_source
                if '❌ Bot detection' in page_text or 'robot' in page_text.lower():
                    print(f"  ⚠ Possible bot detection")
                print(f"  ❌ No products found")
                return None, None
            
            # Extract prices from products
            products = []
            for elem in product_elements:
                try:
                    text = elem.text
                    if not text or len(text) < 5:
                        continue
                    
                    # Extract price
                    price_match = re.search(r'\$(\d+\.?\d*)', text)
                    if not price_match:
                        continue
                    price = float(price_match.group(1))
                    
                    # Extract unit info
                    unit_patterns = [
                        r'(\d+\.?\d*)\s*(lb|oz|kg|g)\b',
                        r'(each|ea|dozen)',
                        r'(\d+)\s*(ct|count)',
                        r'/\s*(lb|oz|kg|each)'
                    ]
                    
                    unit_info = None
                    quantity = 1
                    unit = "unknown"
                    
                    for pattern in unit_patterns:
                        match = re.search(pattern, text, re.IGNORECASE)
                        if match:
                            if len(match.groups()) >= 2:
                                quantity = float(match.group(1))
                                unit = match.group(2)
                            else:
                                unit = match.group(1)
                            unit_info = match.group(0)
                            break
                    
                    if not unit_info:
                        continue
                    
                    price_per_kg = convert_to_price_per_kg(price, quantity, unit)
                    
                    if price_per_kg:
                        products.append({
                            'price': price,
                            'price_per_kg': price_per_kg,
                            'unit': unit_info,
                        })
                
                except Exception as e:
                    continue
            
            if not products:
                print(f"  ❌ No valid products extracted")
                return None, None
            
            # Find cheapest
            cheapest = min(products, key=lambda x: x['price_per_kg'])
            print(f"  ✓ ${cheapest['price_per_kg']}/kg ({cheapest['unit']})")
            
            return cheapest['price_per_kg'], cheapest['unit']
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return None, None
    
    def scrape_all(self):
        """Scrape all ingredients"""
        print("=" * 80)
        print("INSTACART PRICE SCRAPER V2")
        print("=" * 80)
        print(f"Total ingredients: {len(INGREDIENTS)}")
        print("Using extended wait times to avoid bot detection")
        print("=" * 80)
        
        self.setup_driver()
        
        for i, ingredient in enumerate(INGREDIENTS, 1):
            print(f"\n[{i}/{len(INGREDIENTS)}] {ingredient}")
            
            price_per_kg, unit = self.search_ingredient(ingredient)
            
            self.results.append({
                'ingredient': ingredient,
                'price_per_kg': price_per_kg if price_per_kg else 'NA',
                'unit': unit if unit else 'NA'
            })
            
            # Longer delay between searches to appear more human
            time.sleep(4)
        
        self.driver.quit()
        
        print("\n" + "=" * 80)
        print("SCRAPING COMPLETE!")
        print("=" * 80)
    
    def save_csv(self, filename='instacart_prices.csv'):
        """Save results to CSV"""
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg', 'unit'])
            writer.writeheader()
            writer.writerows(self.results)
        
        found = sum(1 for r in self.results if r['price_per_kg'] != 'NA')
        print(f"\n✓ Saved to: {filename}")
        print(f"  Success: {found}/{len(self.results)} ({found/len(self.results)*100:.1f}%)")

if __name__ == '__main__':
    scraper = InstacartScraperV2()
    scraper.scrape_all()
    scraper.save_csv()

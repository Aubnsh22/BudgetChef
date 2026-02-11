"""
Test version of Walmart scraper with just a few sample ingredients
to validate the approach before running the full list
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

# Test with just a few ingredients
TEST_INGREDIENTS = [
    "chicken breast",
    "white rice",
    "onion",
    "milk",
    "eggs",
    "tomato",
    "olive oil",
    "salt"
]

class UnitConverter:
    """Handles conversion of various units to price per kg"""
    
    @staticmethod
    def convert_to_kg(price, quantity, unit):
        """
        Convert price to price per kg
        Returns price_per_kg or None if conversion fails
        """
        unit_lower = unit.lower().strip()
        
        # Standard conversions to kg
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
        
        # Check if unit matches standard conversions
        for key, factor in conversions.items():
            if key in unit_lower:
                kg_amount = quantity * factor
                return price / kg_amount if kg_amount > 0 else None
        
        # Special handling for items sold by piece/count
        piece_weights = {
            'egg': 0.05,  # ~50g per egg
            'dozen': 0.6,  # dozen eggs ~600g
            'each': 0.5,  # average piece weight
            'count': 0.5,
        }
        
        for item, weight_kg in piece_weights.items():
            if item in unit_lower:
                total_kg = quantity * weight_kg
                return price / total_kg if total_kg > 0 else None
        
        return None

class WalmartScraper:
    """Scrapes Walmart.com for ingredient prices"""
    
    def __init__(self, test_mode=True):
        self.driver = None
        self.results = []
        self.test_mode = test_mode
        
    def setup_driver(self):
        """Initialize Chrome driver"""
        options = webdriver.ChromeOptions()
        options.add_argument('--start-maximized')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        self.driver = webdriver.Chrome(options=options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
    def search_ingredient(self, ingredient):
        """Search for ingredient and extract cheapest price"""
        try:
            print(f"\nSearching for: {ingredient}")
            
            # Navigate to Walmart
            self.driver.get("https://www.walmart.com/")
            time.sleep(3)
            
            # Find and use search box
            try:
                search_box = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='search'], input[aria-label='Search']"))
                )
                search_box.clear()
                search_box.send_keys(ingredient)
                search_box.send_keys(Keys.RETURN)
                time.sleep(4)
            except TimeoutException:
                print(f"  ❌ Search box not found")
                return None, None, None
            
            # Wait for results
            try:
                WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "[data-item-id], [data-testid='list-view']"))
                )
                time.sleep(2)
            except TimeoutException:
                print(f"  ❌ No results loaded")
                return None, None, None
            
            # Extract products
            products = []
            
            # Try multiple CSS selectors for product cards
            selectors = [
                "[data-item-id]",
                "[data-testid='list-view'] > div",
                "div[data-automation-id='product-title']",
                ".mb1"
            ]
            
            product_elements = []
            for selector in selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        product_elements = elements
                        print(f"  Found {len(elements)} products using selector: {selector}")
                        break
                except:
                    continue
            
            if not product_elements:
                print(f"  ❌ No product elements found")
                return None, None, None
            
            # Process each product
            for i, elem in enumerate(product_elements[:15]):
                try:
                    # Get all text from element
                    elem_text = elem.text
                    if not elem_text:
                        continue
                    
                    print(f"\n  Product {i+1} text preview: {elem_text[:100]}...")
                    
                    # Extract price - look for various price patterns
                    price = None
                    price_patterns = [
                        r'\$(\d+\.\d{2})',  # $X.XX
                        r'(\d+\.\d{2})',     # X.XX
                        r'\$(\d+)',          # $X
                    ]
                    
                    for pattern in price_patterns:
                        matches = re.findall(pattern, elem_text)
                        if matches:
                            price = float(matches[0])
                            break
                    
                    if not price:
                        continue
                    
                    # Extract unit/size information
                    unit = self._extract_unit_from_text(elem_text)
                    
                    if unit:
                        products.append({
                            'text': elem_text[:200],
                            'price': price,
                            'unit': unit
                        })
                        print(f"    → Price: ${price}, Unit: {unit}")
                    
                except Exception as e:
                    print(f"    Error processing element: {e}")
                    continue
            
            if not products:
                print(f"  ❌ No valid products extracted")
                return None, None, None
            
            # Find cheapest based on price per kg
            cheapest = None
            cheapest_price_per_kg = float('inf')
            
            for product in products:
                quantity, unit = self._parse_quantity_unit(product['unit'])
                price_per_kg = UnitConverter.convert_to_kg(product['price'], quantity, unit)
                
                if price_per_kg and price_per_kg < cheapest_price_per_kg:
                    cheapest_price_per_kg = price_per_kg
                    cheapest = {
                        'price_per_kg': round(price_per_kg, 2),
                        'original_unit': product['unit'],
                        'text': product['text']
                    }
            
            if cheapest:
                print(f"\n  ✓ Best price: ${cheapest['price_per_kg']}/kg (from {cheapest['original_unit']})")
                return cheapest['price_per_kg'], cheapest['original_unit'], cheapest['text']
            else:
                print(f"  ❌ Could not convert any units to price/kg")
                return None, None, None
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return None, None, None
    
    def _extract_unit_from_text(self, text):
        """Extract unit information from product text"""
        text_lower = text.lower()
        
        # Common patterns in product descriptions
        patterns = [
            r'(\d+\.?\d*)\s*(lb|lbs|pound|pounds|oz|ounce|ounces|kg|g|gram|grams)',
            r'(\d+\.?\d*)(lb|oz|kg|g)',
            r'(dozen)',
            r'(\d+)\s*(count|ct|piece|each)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text_lower)
            if match:
                return match.group(0)
        
        return None
    
    def _parse_quantity_unit(self, unit_text):
        """Parse '5 lb' into (5, 'lb')"""
        if not unit_text:
            return 1, "unknown"
        
        num_match = re.search(r'(\d+\.?\d*)', unit_text)
        quantity = float(num_match.group(1)) if num_match else 1
        
        unit = re.sub(r'\d+\.?\d*\s*', '', unit_text).strip()
        
        return quantity, unit if unit else unit_text
    
    def run_test(self):
        """Run test with sample ingredients"""
        print("=" * 70)
        print("WALMART PRICE SCRAPER - TEST MODE")
        print("=" * 70)
        print(f"Testing with {len(TEST_INGREDIENTS)} sample ingredients")
        print("=" * 70)
        
        self.setup_driver()
        
        for i, ingredient in enumerate(TEST_INGREDIENTS, 1):
            print(f"\n[{i}/{len(TEST_INGREDIENTS)}] {ingredient.upper()}")
            print("-" * 70)
            
            price_per_kg, unit, product_text = self.search_ingredient(ingredient)
            
            self.results.append({
                'ingredient': ingredient,
                'price_per_kg': price_per_kg if price_per_kg else 'NA',
                'unit': unit if unit else 'NA'
            })
            
            print("-" * 70)
            
            # Delay between searches
            time.sleep(2)
        
        self.driver.quit()
        
        print("\n" + "=" * 70)
        print("TEST COMPLETE!")
        print("=" * 70)
        
        # Show summary
        print("\nRESULTS SUMMARY:")
        for result in self.results:
            status = "✓" if result['price_per_kg'] != 'NA' else "✗"
            print(f"{status} {result['ingredient']}: ${result['price_per_kg']}/kg ({result['unit']})")
    
    def save_to_csv(self, filename='walmart_prices_test.csv'):
        """Save results to CSV"""
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg', 'unit'])
            writer.writeheader()
            writer.writerows(self.results)
        
        found = sum(1 for r in self.results if r['price_per_kg'] != 'NA')
        print(f"\n✓ Saved to: {filename}")
        print(f"  Success rate: {found}/{len(self.results)} ({found/len(self.results)*100:.1f}%)")

def main():
    scraper = WalmartScraper()
    scraper.run_test()
    scraper.save_to_csv()

if __name__ == '__main__':
    main()

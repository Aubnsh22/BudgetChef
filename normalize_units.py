"""
Normalize all units in target_prices.csv to price per kg (solids) or price per liter (liquids)
"""

import csv
import re

# Standard conversions
CONVERSIONS = {
    'lb': 0.453592,      # kg
    'lbs': 0.453592,
    'pound': 0.453592,
    'pounds': 0.453592,
    'oz': 0.0283495,     # kg
    'ounce': 0.0283495,
    'ounces': 0.0283495,
    'g': 0.001,          # kg
    'gram': 0.001,
    'grams': 0.001,
    'kg': 1.0,
    'kilogram': 1.0,
}

LIQUID_CONVERSIONS = {
    'gallon': 3.785,     # L
    'quart': 0.946,      # L
    'pint': 0.473,       # L
    'fl oz': 0.0295735,  # L
    'oz': 0.0295735,     # L for liquids
    'ml': 0.001,         # L
    'l': 1.0,
    'liter': 1.0,
}

# Items sold by piece - estimated weights in kg
PIECE_WEIGHTS = {
    'chicken eggs': 0.05,
    'duck eggs': 0.07,
    'quail eggs': 0.01,
    'avocado': 0.2,
    'lemon': 0.1,
    'lime': 0.08,
    'orange': 0.15,
    'apple': 0.15,
    'banana': 0.12,
    'pear': 0.15,
    'peach': 0.15,
    'mango': 0.35,
    'kiwi': 0.07,
    'pomegranate': 0.3,
    'pineapple': 1.0,
    'coconut': 1.5,
    'watermelon': 5.0,
    'cantaloupe': 1.5,
    'melon': 1.5,
}

# Liquid ingredients
LIQUIDS = [
    'milk', 'goat milk', 'yogurt', 'olive oil', 'canola oil', 'coconut oil',
    'avocado oil', 'sunflower oil', 'peanut oil', 'sesame oil', 'vinegar',
    'soy sauce', 'coconut milk', 'maple syrup', 'honey'
]

def is_liquid(ingredient):
    """Check if ingredient is a liquid"""
    return any(liquid in ingredient.lower() for liquid in LIQUIDS)

def parse_unit(unit_str):
    """Parse unit string to extract quantity and unit type"""
    unit_lower = unit_str.lower().strip()
    
    # Check for "per lb", "per oz", etc.
    if 'per' in unit_lower:
        # Extract unit after "per"
        match = re.search(r'per\s+(\w+)', unit_lower)
        if match:
            return 1.0, match.group(1)
    
    # Check for quantity + unit (e.g., "5 lb", "16 oz")
    match = re.search(r'(\d+\.?\d*)\s*(\w+)', unit_lower)
    if match:
        return float(match.group(1)), match.group(2)
    
    # Check for "dozen", "each", etc.
    if 'dozen' in unit_lower:
        return 12, 'each'
    elif 'each' in unit_lower or 'ea' == unit_lower:
        return 1, 'each'
    
    return 1.0, unit_lower

def convert_to_normalized(price, unit_str, ingredient):
    """
    Convert price to price per kg (solids) or price per liter (liquids)
    Returns: (normalized_price, normalized_unit)
    """
    quantity, unit = parse_unit(unit_str)
    
    # Determine if liquid or solid
    liquid = is_liquid(ingredient)
    
    if liquid:
        # Convert to price per liter
        for unit_key, factor in LIQUID_CONVERSIONS.items():
            if unit_key in unit.lower():
                volume_liters = quantity * factor
                if volume_liters > 0:
                    price_per_liter = round(price / volume_liters, 2)
                    return price_per_liter, 'L'
        
        # If can't find conversion, assume it's in oz and treat as fl oz
        if 'oz' in unit:
            volume_liters = quantity * 0.0295735
            price_per_liter = round(price / volume_liters, 2)
            return price_per_liter, 'L'
    
    # Solid items - convert to price per kg
    # Check standard weight conversions
    for unit_key, factor in CONVERSIONS.items():
        if unit_key in unit.lower():
            weight_kg = quantity * factor
            if weight_kg > 0:
                price_per_kg = round(price / weight_kg, 2)
                return price_per_kg, 'kg'
    
    # Check if sold by piece
    if 'each' in unit.lower() or 'ea' == unit:
        if ingredient in PIECE_WEIGHTS:
            weight_kg = PIECE_WEIGHTS[ingredient] * quantity
            price_per_kg = round(price / weight_kg, 2)
            return price_per_kg, 'kg'
        elif 'dozen' in unit_str.lower() or quantity == 12:
            # Assume eggs if sold by dozen
            weight_kg = 0.6  # dozen eggs ≈ 600g
            price_per_kg = round(price / weight_kg, 2)
            return price_per_kg, 'kg'
    
    # Pint for berries (solid, not liquid)
    if 'pint' in unit.lower() and any(berry in ingredient for berry in ['berry', 'blueberry', 'raspberry', 'blackberry', 'strawberry']):
        # Pint of berries ≈ 340g
        weight_kg = 0.34
        price_per_kg = round(price / weight_kg, 2)
        return price_per_kg, 'kg'
    
    # If we can't convert, return original
    return price, unit_str

def normalize_csv(input_file, output_file):
    """Normalize all prices in CSV"""
    results = []
    
    with open(input_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    
    print("=" * 80)
    print("NORMALIZING UNITS TO PRICE PER KG/L")
    print("=" * 80)
    print(f"Processing {len(rows)} ingredients...")
    print("=" * 80)
    
    for row in rows:
        ingredient = row['ingredient']
        price = float(row['price_per_kg'])  # This is actually the original price
        unit = row['unit']
        source = row['source']
        
        # Convert to normalized
        normalized_price, normalized_unit = convert_to_normalized(price, unit, ingredient)
        
        results.append({
            'ingredient': ingredient,
            'price_per_kg': normalized_price,
            'unit': normalized_unit,
            'source': source
        })
        
        print(f"{ingredient:30} ${price:6.2f} {unit:15} → ${normalized_price:6.2f}/{normalized_unit}")
    
    # Write output
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['ingredient', 'price_per_kg', 'unit', 'source'])
        writer.writeheader()
        writer.writerows(results)
    
    print("\n" + "=" * 80)
    print(f"✓ Normalized CSV saved to: {output_file}")
    print(f"✓ Total ingredients: {len(results)}")
    
    # Show distribution
    kg_count = sum(1 for r in results if r['unit'] == 'kg')
    l_count = sum(1 for r in results if r['unit'] == 'L')
    print(f"✓ Solids (kg): {kg_count}")
    print(f"✓ Liquids (L): {l_count}")
    print("=" * 80)

if __name__ == '__main__':
    normalize_csv('target_prices.csv', 'target_prices_normalized.csv')

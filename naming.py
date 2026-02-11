import pandas as pd
import re
import numpy as np

# 1️⃣ Load the CSV file
try:
    df = pd.read_csv('SeriesReport-20260123091504_8d24a7.csv', skiprows=3)
    df.columns = [col.replace('\n', ' ').strip() for col in df.columns]
    df = df.set_index('Series ID')
except Exception as e:
    print(f"Error loading CSV: {e}")
    exit()

# 2️⃣ Categorized Mapping for Meal Logic
# Categories: Protein, Carb, Veg, Fruit, Dairy, Fat/Other
categories = {
    "Carb": {
        "APU0000701111": "Flour",
        "APU0000701312": "Rice",
        "APU0000701322": "Pasta",
        "APU0000702111": "White Bread",
        "APU0000712112": "Potatoes",
    },
    "Protein": {
        "APU0000FC1101": "Ground Beef",
        "APU0000704312": "Ham",
        "APU0000706111": "Chicken Whole",
        "APU0000FF1101": "Chicken Breast",
        "APU0000706212": "Chicken Legs",
        "APU0000708111": "Eggs",
        "APU0000714233": "Dried Beans",
        "APU0000707111": "Tuna",
        "APU0000706311": "Turkey",
        "APU0000704111": "Bacon",
        "APU0000704421": "Sausage",
        "APU0000705141": "Beef Liver",
    },
    "Veg": {
        "APU0000712211": "Lettuce",
        "APU0000712311": "Tomatoes",
        "APU0000712401": "Cabbage",
        "APU0000712402": "Celery",
        "APU0000712403": "Carrots",
        "APU0000712404": "Onions",
        "APU0000712406": "Peppers",
        "APU0000712411": "Mushrooms",
        "APU0000712412": "Broccoli",
    },
    "Fruit": {
        "APU0000711111": "Apples",
        "APU0000711211": "Bananas",
        "APU0000711311": "Oranges",
        "APU0000711411": "Grapefruit",
        "APU0000711412": "Lemons",
        "APU0000711413": "Pears",
        "APU0000711414": "Peaches",
        "APU0000711415": "Strawberries",
        "APU0000711417": "Grapes",
    },
    "Dairy": {
        "APU0000709112": "Milk", 
        "APU0000FS1101": "Butter",
        "APU0000FJ4101": "Yogurt",
        "APU0000710212": "Cheese",
    },
    "Fat/Other": {
        "APU0000715211": "Sugar",
    }
}

# 3️⃣ Price Extraction Logic
month_cols = [col for col in df.columns if '2025' in col]

def get_latest_price(series_id):
    if series_id not in df.index:
        return None
    row = df.loc[series_id]
    for col in reversed(month_cols):
        val = row[col]
        if pd.notna(val) and val != '':
            try:
                return float(val)
            except:
                continue
    return None

# 4️⃣ Consolidate and Deduplicate
final_data = [] # List of dicts for DataFrame
seen_ingredients = set()

for category, items in categories.items():
    for series_id, name in items.items():
        if name in seen_ingredients:
            continue
        
        price = get_latest_price(series_id)
        # Mark missing prices clearly
        price_val = price if price is not None else "MISSING"
        
        final_data.append({
            "Ingredient": name,
            "Category": category,
            "Price": price_val
        })
        seen_ingredients.add(name)

# 5️⃣ Save to CSV
output_df = pd.DataFrame(final_data)
output_file = 'ingredient_prices.csv'
output_df.to_csv(output_file, index=False)

print(f"✅ Success! Optimized meal planning dataset with {len(output_df)} ingredients.")
print(f"📁 Final CSV: {output_file}")
print("\nPreview:")
print(output_df.head(20))

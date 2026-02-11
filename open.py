import pandas as pd
import random

# ==========================================
# 1. LOAD DATA
# ==========================================
try:
    df = pd.read_csv('ingredients.csv')
except FileNotFoundError:
    print("❌ Error: 'ingredients.csv' not found.")
    exit()

# ==========================================
# 2. SMART CATEGORIZATION & TAGGING
# ==========================================
# We assign 'Tags' to ingredients to ensure flavor compatibility.
# Tags: [Italian, Asian, Mexican, American, Mediterranean, Indian, General]

INGREDIENT_TAGS = {
    # Carbs
    "rice": ["Asian", "Mexican", "Indian", "General"],
    "pasta": ["Italian", "General"],
    "spaghetti": ["Italian", "General"],
    "noodles": ["Asian"],
    "potato": ["American", "General", "Indian"],
    "bread": ["American", "General", "Italian"],
    "tortillas": ["Mexican"],
    "oats": ["Breakfast"],
    "quinoa": ["General", "Mediterranean"],

    # Proteins
    "chicken": ["General", "Asian", "Mexican", "Italian"],
    "turkey": ["American", "General"],
    "beef": ["American", "Italian", "General"],
    "steak": ["American", "General"],
    "pork": ["Asian", "American", "General"],
    "bacon": ["Breakfast", "American"],
    "salmon": ["General", "Mediterranean"],
    "tuna": ["General", "Asian"],
    "shrimp": ["Asian", "Mediterranean"],
    "tofu": ["Asian"],
    "lentils": ["Indian", "Mediterranean"],
    "beans": ["Mexican", "American"],
    "chickpeas": ["Mediterranean", "Indian"],
    "eggs": ["Breakfast", "General"],

    # Vegetables
    "tomato": ["Italian", "Mexican", "Mediterranean"],
    "broccoli": ["Asian", "American", "General"],
    "spinach": ["Italian", "Mediterranean", "General"],
    "onion": ["General"],
    "garlic": ["General"],
    "ginger": ["Asian", "Indian"],
    "peppers": ["Mexican", "Mediterranean"],
    "avocado": ["Mexican", "Breakfast"],
    "mushroom": ["Italian", "Asian", "General"],
    "corn": ["Mexican", "American"],
    "carrot": ["General", "American"],
    "cabbage": ["Asian", "General"],
    "asparagus": ["American", "General"],

    # Fats/Spices/Sauces
    "olive oil": ["Italian", "Mediterranean"],
    "butter": ["American", "French", "General"],
    "soy sauce": ["Asian"],
    "sesame oil": ["Asian"],
    "basil": ["Italian"],
    "oregano": ["Italian", "Mexican"],
    "cumin": ["Mexican", "Indian"],
    "cilantro": ["Mexican", "Asian"],
    "rosemary": ["American", "Italian"],
    "cheese": ["Italian", "American"],
    "parmesan": ["Italian"],
    "lemon": ["Mediterranean", "General"]
}

# ==========================================
# 3. HELPER LISTS (For random selection)
# ==========================================
# We define pools of ingredients to pick from if no specific tag match is found
LIST_CARBS = ["White rice", "Brown rice", "Pasta", "Spaghetti", "White potatoes", "Sweet potatoes", "Bread", "Quinoa"]
LIST_VEG_COMMON = ["Broccoli", "Carrots", "Spinach", "Tomato", "Asparagus", "Green beans", "Zucchini"]
LIST_VEG_AROMATIC = ["Garlic", "White onion", "Red onion", "Ginger"]
LIST_PROTEIN_ANIMAL = ["Chicken breast", "Beef steak", "Salmon", "Ground beef", "Pork chops", "Chicken thighs"]
LIST_PROTEIN_PLANT = ["Tofu", "Lentils", "Chickpeas", "Black beans"]
LIST_FATS = ["Olive oil", "Butter", "Canola oil", "Sesame oil"]
LIST_SPICES = ["Salt", "Black pepper", "Paprika", "Garlic powder", "Cumin", "Basil"]

# ==========================================
# 4. PRICE DATABASE (2025 Market Data)
# ==========================================
PRICE_DB = {
    "chicken breast": (4.19, "1 lb"), "chicken thighs": (1.99, "1 lb"), "whole chicken": (1.79, "1 lb"),
    "beef ground": (6.19, "1 lb"), "beef steak": (11.99, "1 lb"), "salmon": (11.99, "1 lb"), 
    "eggs": (3.50, "1 dozen"), "tofu": (2.49, "14 oz block"), "lentils": (1.49, "1 lb"),
    "rice": (1.20, "1 lb"), "pasta": (1.29, "1 lb box"), "potato": (0.89, "1 lb"), 
    "bread": (2.49, "1 loaf"), "oats": (1.49, "18 oz tube"),
    "onion": (0.99, "1 lb"), "garlic": (0.60, "1 head"), "tomato": (1.99, "1 lb"), 
    "spinach": (2.99, "10 oz bag"), "broccoli": (1.79, "1 lb"), "avocado": (1.25, "1 piece"),
    "milk": (3.89, "1 gallon"), "cheese": (5.49, "1 lb"), "butter": (4.49, "1 lb"), 
    "olive oil": (10.99, "16.9 oz bottle"), "salt": (0.99, "26 oz container")
}

def get_tags(name):
    name_lower = name.lower()
    for key, tags in INGREDIENT_TAGS.items():
        if key in name_lower:
            return tags
    return ["General"]

def get_best_match(my_tags, candidate_list, exclude_name):
    """Finds an ingredient in the list that shares a tag (Cuisine)."""
    # First, try to find a match with the same cuisine tag
    candidates = [c for c in candidate_list if c.lower() not in exclude_name.lower()]
    random.shuffle(candidates) # Shuffle to get variety
    
    for cand in candidates:
        cand_tags = get_tags(cand)
        # Check intersection of tags (e.g. both have "Italian")
        common = set(my_tags).intersection(set(cand_tags))
        if common and "General" not in common: # Prefer specific cuisines
            return cand
        if common:
            return cand
            
    # Fallback: Just pick one
    return candidates[0] if candidates else "Rice"

# ==========================================
# 5. GENERATION LOGIC
# ==========================================
def process_ingredient(row):
    name = str(row['name'])
    cat = str(row['categorie'])
    tags = get_tags(name)
    
    # --- Price Logic ---
    price, unit = (4.99, "1 unit") # Default
    for k, v in PRICE_DB.items():
        if k in name.lower():
            price, unit = v
            break
            
    # --- Compatibility Logic ---
    pairs = []
    
    if "Animal Proteins" in cat:
        # Rule: Protein + Carb (10) + Veg (9) + Fat (7)
        carb = get_best_match(tags, LIST_CARBS, name)
        veg = get_best_match(tags, LIST_VEG_COMMON, name)
        arom = get_best_match(tags, LIST_VEG_AROMATIC, name)
        fat = get_best_match(tags, LIST_FATS, name)
        
        pairs.append(f"{carb}:10")
        pairs.append(f"{veg}:9")
        pairs.append(f"{arom}:7")
        pairs.append(f"{fat}:6")

    elif "Plant Proteins" in cat:
        # Rule: Avoid High-Carb priority 10. 
        # Tofu can pair with Rice (10). Lentils should pair with Veg (9) or Spice (8).
        if "tofu" in name.lower():
            carb = get_best_match(tags, LIST_CARBS, name)
            pairs.append(f"{carb}:10")
        else:
            # Lentils/Beans logic
            veg = get_best_match(tags, LIST_VEG_COMMON, name)
            pairs.append(f"{veg}:9") # Priority 9 (not 10)
            
            carb = get_best_match(tags, LIST_CARBS, name)
            pairs.append(f"{carb}:8") # Downgraded Carb priority
        
        spice = get_best_match(tags, LIST_SPICES, name)
        pairs.append(f"{spice}:7")

    elif "Carbs" in cat:
        # Rule: Carb + Protein (10) + Veg (8)
        prot = get_best_match(tags, LIST_PROTEIN_ANIMAL, name)
        veg = get_best_match(tags, LIST_VEG_COMMON, name)
        fat = get_best_match(tags, LIST_FATS, name)
        
        pairs.append(f"{prot}:10")
        pairs.append(f"{veg}:8")
        pairs.append(f"{fat}:7")

    elif "Vegetables" in cat:
        # Rule: Veg + Protein (9) + Carb (8). NEVER 10.
        prot = get_best_match(tags, LIST_PROTEIN_ANIMAL, name)
        carb = get_best_match(tags, LIST_CARBS, name)
        arom = get_best_match(tags, LIST_VEG_AROMATIC, name)
        
        pairs.append(f"{prot}:9")
        pairs.append(f"{carb}:8")
        pairs.append(f"{arom}:7")

    elif "Fats" in cat or "Herbs" in cat:
        # Rule: Max priority 9. Usually pairs with what it cooks.
        target_veg = get_best_match(tags, LIST_VEG_COMMON, name)
        target_prot = get_best_match(tags, LIST_PROTEIN_ANIMAL, name)
        target_carb = get_best_match(tags, LIST_CARBS, name)
        
        pairs.append(f"{target_veg}:8")
        pairs.append(f"{target_prot}:7")
        pairs.append(f"{target_carb}:6")
        
    elif "Fruits" in cat:
        pairs.append("Greek yogurt:10")
        pairs.append("Oats:9")
        pairs.append("Honey:8")

    else:
        # Fallback for Pantry/Other
        pairs.append("Chicken breast:8")
        pairs.append("Rice:7")

    return pd.Series([price, unit, ", ".join(pairs)])

# ==========================================
# 6. EXECUTE
# ==========================================
print("⏳ Generating fully logical meal data...")
df[['Price_USD', 'Quantity_Unit', 'compatible_with']] = df.apply(process_ingredient, axis=1)

output_file = 'ingredients_final_smart.csv'
df.to_csv(output_file, index=False)
print(f"✅ Success! Smart logic applied. Saved to: {output_file}")
print("\nSample Output:")
print(df[['name', 'compatible_with']].head(10))
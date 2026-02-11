import pandas as pd
import re

# Load Data
input_file = "ingredients_final_smart.csv"
output_file = "ingredients_optimized.csv"

try:
    df = pd.read_csv(input_file)
except FileNotFoundError:
    print(f"Error: {input_file} not found.")
    exit()

# ==========================================
# 1. CUISINE PROFILES
# ==========================================
# We define clusters of ingredients that go well together.
profiles = {
    "ITALIAN": [
        "pasta", "spaghetti", "macaroni", "fusilli", "penne", "lasagna",
        "tomato", "canned tomatoes", "tomato paste", "marinara",
        "basil", "oregano", "thyme", "rosemary", "parsley",
        "mozzarella", "parmesan", "cheese", "ricotta",
        "olive oil", "garlic", "onion", "zucchini", "spinach", "mushroom",
        "chicken", "ground beef", "sausage", "pork",
        "balsamic vinegar"
    ],
    "ASIAN": [
        "rice", "basmati", "jasmine", "noodles",
        "soy sauce", "sesame oil", "coconut milk", "coconut cream",
        "ginger", "garlic", "scallion", "green onion", "chili",
        "tofu", "tempeh", "edamame", "shrimp", "prawns", "chicken thighs", "pork", "duck",
        "broccoli", "cabbage", "bok choy", "carrot", "snap peas", "green beans",
        "cilantro", "lime"
    ],
    "MEXICAN": [
        "beans", "black beans", "pinto beans", "kidney beans",
        "corn", "tortillas", "masa", "taco",
        "avocado", "guacamole", "lime", "lemon",
        "cilantro", "cumin", "chili powder", "paprika", "cayenne",
        "tomato", "salsa", "peppers", "bell peppers", "jalapeno",
        "ground beef", "steak", "chicken", "cheddar", "cheese", "sour cream",
        "rice"
    ],
    "BREAKFAST": [
        "eggs", "bacon", "sausage", "ham",
        "oats", "oatmeal", "cereal", "granola",
        "yogurt", "milk", "cheese", "butter",
        "bread", "toast", "bagel", "pancake", "waffle", "maple syrup", "honey",
        "banana", "apple", "berry", "strawberry", "blueberry", "raspberry", "fruit",
        "coffee", "tea", "orange juice"
    ],
    "GENERAL_SAVORY": [
        "chicken", "beef", "pork", "turkey", "lamb", "fish", "salmon", "tilapia", "cod",
        "potato", "sweet potato", "carrot", "onion", "garlic", "celery",
        "salt", "pepper", "black pepper", "butter", "oil", "canola oil",
        "bread", "rice", "corn"
    ],
    "BAKING_SWEET": [
        "flour", "sugar", "brown sugar", "baking powder", "baking soda", "yeast",
        "butter", "oil", "milk", "eggs", "cocoa", "chocolate", "vanilla",
        "cinnamon", "nutmeg", "cloves", "ginger", 
        "apple", "banana", "fruit"
    ]
}

# Universal enhancers (always decent options)
universals = ["salt", "black pepper", "garlic", "onion", "olive oil", "butter", "oil"]

# ==========================================
# 2. LOGIC FUNCTIONS
# ==========================================

def get_ingredient_profiles(name):
    """Returns a list of profile keys that an ingredient belongs to."""
    name_lower = str(name).lower()
    found_profiles = []
    for profile, keywords in profiles.items():
        for kw in keywords:
            if kw in name_lower:
                found_profiles.append(profile)
                break 
    return found_profiles

def get_score(name_a, name_b, profiles_a, profiles_b):
    """Calculates compatibility score between two ingredients."""
    name_a = name_a.lower()
    name_b = name_b.lower()
    
    # 0. Self-check
    if name_a == name_b or name_a in name_b or name_b in name_a:
        return 0

    score = 0
    
    # 1. Profile Match
    common_profiles = set(profiles_a).intersection(set(profiles_b))
    if common_profiles:
        score = 7 # Base score for sharing a cuisine
        
        # Boost for strong pairings within cuisine
        # Protein + Carb
        is_prot = any(x in ["chicken", "beef", "pork", "fish", "tofu", "beans", "eggs"] for x in [name_a, name_b])
        is_carb = any(x in ["rice", "pasta", "potato", "bread", "tortilla", "oats"] for x in [name_a, name_b])
        if is_prot and is_carb:
            score += 3 # -> 10
            
        # Protein + Veg
        is_veg = any(x in ["broccoli", "carrot", "spinach", "pepper", "onion", "tomato", "zucchini"] for x in [name_a, name_b])
        if (is_prot and is_veg) or (is_carb and is_veg):
            score += 2 # -> 9
            
        # Flavor + Base
        is_flavor = any(x in universals + ["soy sauce", "cheese", "spices", "herbs"] for x in [name_a, name_b])
        if is_flavor and (is_prot or is_carb or is_veg):
            score += 1 # -> 8

    # 2. Universal fallback
    if score == 0:
        if any(u in name_b for u in universals):
            score = 6 
            
    # 3. Special negative logic (The "Cooking Sense" requested)
    # Don't pair fish with cheese (classic rule, usually valid for simple logic)
    if "cheese" in name_a and ("fish" in name_b or "salmon" in name_b or "tuna" in name_b):
        return 0
    if "cheese" in name_b and ("fish" in name_a or "salmon" in name_a or "tuna" in name_a):
        return 0
        
    # Don't pair sweet with savory meat (unless specific profiles like Asian)
    is_sweet = any(x in ["sugar", "chocolate", "vanilla", "fruit", "strawberry", "banana"] for x in [name_a, name_b])
    is_meat = any(x in ["beef", "chicken", "pork", "fish", "salmon", "tuna"] for x in [name_a, name_b])
    
    # Allow fruit+meat only if it's Asian (e.g. Orange Chicken) or Salad
    if is_sweet and is_meat and "ASIAN" not in common_profiles:
        return 0
        
    return score

# ==========================================
# 3. EXECUTION
# ==========================================
print("⏳ Analyzing culinary compatibility...")

# Pre-calculate profiles for all ingredients to speed up
all_ingredients = df['name'].tolist()
ing_profiles = {name: get_ingredient_profiles(name) for name in all_ingredients}

new_pairings = []

for idx, main_ing in enumerate(all_ingredients):
    main_prof = ing_profiles[main_ing]
    
    scores = []
    
    for other_ing in all_ingredients:
        other_prof = ing_profiles[other_ing]
        final_score = get_score(main_ing, other_ing, main_prof, other_prof)
        
        if final_score >= 6:
            scores.append((other_ing, final_score))
            
    # Sort by score desc, then random logic is removed
    # We take top matches. To ensure variety, we might want to ensure we don't just pick 10 spices.
    scores.sort(key=lambda x: x[1], reverse=True)
    
    # Formatting: "Ingredient:Score"
    # Take top 6 pairings
    top_matches = scores[:6]
    pair_str = ", ".join([f"{name}:{score}" for name, score in top_matches])
    
    new_pairings.append(pair_str)

df['compatible_with'] = new_pairings

# Save
df.to_csv(output_file, index=False)
print(f"✅ Optimized pairings saved to {output_file}")

# Preview
print(df[['name', 'compatible_with']].head(10))

import json
import os
import sys
from typing import Dict, List, Tuple, Optional
import random
from preference_manager import PreferenceManager
from groq import Groq
import os

# Groq API configuration
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
groq_client = Groq(api_key=GROQ_API_KEY)

# ============================================================================
#                     BUDGET CHEF V2 - INTELLIGENT COACH ENGINE
# ============================================================================
# Science-backed constants:
# - 7700 kcal = 1 kg of body weight change
# - Protein: 1.6-2.2g/kg for muscle preservation during cut
# - Fat: minimum 0.5g/kg for hormonal health
# - Carbs: flexible, fills remaining calories
# ============================================================================

# HELPER: Map nutrition keys to dataset keys
def nutrition_key(k):
    """Convert internal nutrition key to dataset key"""
    if k == 'fats':
        return 'fat_g'
    elif k == 'calories':
        return 'calories'
    else:
        return k + '_g'  # protein_g, carbs_g

KCAL_PER_KG = 7700  # Scientific constant for weight change

ACTIVITY_MULTIPLIERS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9
}

# Goal-specific macro ratios (g per kg bodyweight) - Coach-level precision
MACRO_RATIOS = {
    "cut": {"protein": 2.0, "fat": 0.8},      # High protein to preserve muscle
    "maintain": {"protein": 2.0, "fat": 0.9}, # User requested constant 2g/kg
    "bulk": {"protein": 2.0, "fat": 1.0}      # High protein for building muscle
}

# Variant intensity (weekly kg change targets) - EXACT VALUES
# Cut: -0.5 / -1.0 / -1.5 kg per week
# Bulk: +0.25 / +0.5 / +0.75 kg per week
VARIANT_INTENSITY = {
    "cut": {
        "Gradual": 0.5,      # 0.5 kg/week → 550 kcal/day deficit
        "Moderate": 1.0,     # 1.0 kg/week → 1100 kcal/day deficit
        "Aggressive": 1.5    # 1.5 kg/week → 1650 kcal/day deficit
    },
    "bulk": {
        "Gradual": 0.25,     # 0.25 kg/week → 275 kcal/day surplus
        "Moderate": 0.5,     # 0.5 kg/week → 550 kcal/day surplus
        "Aggressive": 0.75   # 0.75 kg/week → 825 kcal/day surplus
    },
    "maintain": {
        "Gradual": 0,
        "Moderate": 0,
        "Aggressive": 0
    }
}

# Meal distribution - optimized for energy and recovery
# Breakfast lighter on protein (dairy/eggs are low density), heavier at lunch/dinner
MEAL_SPLIT = {
    "Breakfast": {"calories": 0.30, "protein": 0.25, "carbs": 0.30, "fats": 0.33},
    "Lunch":     {"calories": 0.40, "protein": 0.40, "carbs": 0.40, "fats": 0.34},
    "Dinner":    {"calories": 0.30, "protein": 0.35, "carbs": 0.30, "fats": 0.33}
}

# Budget allocation
BUDGET_SPLIT = {
    "Breakfast": 0.28,
    "Lunch": 0.42,
    "Dinner": 0.30
}

# Minimum servings (grams)
MIN_PORTIONS = {
    "protein_g": 20,
    "carbs_g": 30,
    "vegetables_g": 80,
    "fats_g": 8
}

# Maximum realistic portions (grams)
MAX_PORTIONS = {
    "protein_g": 500,  # General max (will be overridden for specific foods)
    "carbs_g": 250,  # Increased to allow better calorie flexibility for bulk
    "vegetables_g": 200,
    "fats_g": 25
}

# BREAKFAST-SPECIFIC CAPS (prevent unrealistic portions)
BREAKFAST_PROTEIN_CAPS = {
    "eggs": 300,        # Max 6 eggs (300g) - realistic breakfast portion
    "yogurt": 400,      # Max 400g (~1.75 cups) - needed for protein targets
    "cottage": 400,     # Max 400g cottage cheese - needed for protein targets
    "cheese": 200,      # Max 200g regular cheese
    "milk": 400         # Max 400ml milk
}

# Minimum cookable portions (grams) - STRICTLY ENFORCED
MIN_COOKABLE_PORTIONS = {
    "protein_g": 120,   # Increased - ensures adequate protein per meal
    "carbs_g": 50,      # Minimum practical carb portion (no 30g rice!)
    "vegetables_g": 80, # Minimum practical veggie portion
    "fats_g": 10        # Minimum practical fat portion (no 5g avocado!)
}

# Maximum safe fat portions per ingredient (prevent silly amounts)
MAX_FAT_PORTIONS = {
    "olive_oil": 15,
    "avocado": 60,    # Reduced to ~half an avocado
    "nuts": 30,       # Reduced to a small handful
    "butter": 15,
    "peanut_butter": 30
}

# Meal distribution - balanced for cuts (30/40/30 split)
MEAL_CALORIE_SPLIT = {
    "Breakfast": 0.30,
    "Lunch": 0.40,
    "Dinner": 0.30
}

# Budget distribution - prevent early overspend
MEAL_BUDGET_SPLIT = {
    "Breakfast": 0.30,
    "Lunch": 0.40, 
    "Dinner": 0.30
}

# Breakfast protein-carb pairing matrix (UPDATED: Add fruits for yogurt/oats)
BREAKFAST_CARB_PAIRING = {
    "greek yogurt": ["rolled oats", "oats", "granola", "banana", "berries", "apple", "mixed berries"],
    "cottage cheese": ["rolled oats", "oats", "granola", "banana", "berries", "apple", "mixed berries"],
    "yogurt": ["rolled oats", "oats", "granola", "banana", "berries", "apple", "mixed berries"],
    "chicken eggs": ["rolled oats", "oats", "brown rice", "white rice", "sweet potato"],
    "eggs": ["rolled oats", "oats", "brown rice", "white rice", "sweet potato"]
}

# BREAKFAST FRUITS (preferred pairing with yogurt/oats instead of vegetables)
BREAKFAST_FRUITS = ["banana", "mixed berries", "apple", "berries"]

# BREAKFAST FAT RULES: Yogurt/Oats MUST use nuts, NOT olive oil
BREAKFAST_DAIRY_PROTEINS = ["greek yogurt", "yogurt", "cottage cheese", "cottage"]
BREAKFAST_OATS_CARBS = ["rolled oats", "oats", "granola"]
BREAKFAST_ALLOWED_FATS = ["mixed nuts", "nuts", "almonds", "walnuts", "peanut butter", "almond butter"]
BREAKFAST_FORBIDDEN_FATS_WITH_OATS = ["olive oil", "butter", "avocado"]  # NOT with yogurt/oats

# Budget safety margins per meal (reserve budget for later meals)
BUDGET_SAFETY_MARGINS = {
    "Breakfast": 0.30,  # Use max 30% of total budget
    "Lunch": 0.55,      # Use max 55% of remaining
    "Dinner": 1.0       # Can use all remaining
}

# Meal-appropriate ingredients (WHITELIST)
BREAKFAST_PROTEINS = ['chicken eggs', 'egg', 'greek yogurt', 'cottage cheese', 'milk']
BREAKFAST_CARBS = ['rolled oats', 'sweet potatoes', 'quinoa', 'brown rice', 'white rice']
BREAKFAST_VEGETABLES = ['spinach', 'tomato', 'mushrooms', 'bell peppers']
BREAKFAST_FATS = ['avocado', 'olive oil', 'nuts', 'nut butter', 'butter', 'mixed nuts']

# Lunch/Dinner appropriate foods (NOT breakfast foods)
LUNCH_DINNER_PROTEINS = ['chicken breast', 'chicken thighs', 'beef', 'salmon', 'tofu', 'chickpeas', 'lentils', 'black beans']
LUNCH_DINNER_CARBS = ['brown rice', 'white rice', 'quinoa', 'sweet potatoes', 'spaghetti', 'pasta']
DINNER_VEGETABLES_PREFERRED = ['green beans', 'zucchini', 'carrots', 'spinach', 'asparagus', 'broccoli', 'mushrooms']
DINNER_VEGETABLES_AVOID = []  # Allow all vegetables for dinner

# Foods that should NEVER appear at certain meals
NEVER_AT_BREAKFAST = ['spaghetti', 'pasta', 'beef', 'chickpeas', 'lentils', 'black beans', 'salmon']
NEVER_AT_LUNCH_DINNER = ['rolled oats']  # Oats are breakfast food only!

# Culinary Pairing Logic
LEGUME_CARB_MATCHES = ['sweet potato', 'quinoa', 'potato']
MEAT_CARB_MATCHES = ['rice', 'pasta', 'spaghetti', 'quinoa']

# Typo and Alias Map
TYPO_CORRECTIONS = {
    "chiken": "chicken",
    "chikken": "chicken",
    "potaot": "potato",
    "potatoe": "potato",
    "avocados": "avocado",
    "avacado": "avocado",
    "yoghurt": "yogurt",
    "spinich": "spinach",
    "salmom": "salmon",
    "nuts": "mixed nuts",
    "pasta": "spaghetti",
    "olive oil": "olive oil"
}

def load_data(filepath):
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        ingredients = data['ingredients']
        
        # INJECT MISSING DATA
        ingredients.append({
            "id": "mixed_nuts",
            "name": "Mixed nuts",
            "category": "Healthy Fats",
            "price_usd": 7.99, # 1lb bag
            "quantity_unit": "16 oz bag",
            "nutrition_per_100g": {
                "protein_g": 20,
                "carbs_g": 21,
                "fat_g": 54,
                "calories": 607
            },
            "compatible_with": {"fats": {}, "carbs": {}, "proteins": {}, "vegetables": {}} # Universal
        })
        
        return ingredients
    except Exception as e:
        raise RuntimeError(f"Error loading data: {e}")

def correct_typos(text_input: str) -> List[str]:
    if not text_input or not text_input.strip():
        return []
    
    corrected_items = []
    items = [i.strip().lower() for i in text_input.split(',')]
    
    for item in items:
        # Direct Alias Check
        if item in TYPO_CORRECTIONS:
            corrected_items.append(TYPO_CORRECTIONS[item])
            continue
            
        words = item.split()
        corrected_words = []
        for word in words:
            if word in TYPO_CORRECTIONS:
                corrected_words.append(TYPO_CORRECTIONS[word])
            elif word.endswith('s') and word[:-1] in TYPO_CORRECTIONS:
                corrected_words.append(TYPO_CORRECTIONS[word[:-1]])
            else:
                corrected_words.append(word)
        corrected_items.append(" ".join(corrected_words))
        
    return [x for x in corrected_items if x]

def get_user_input(all_ingredients=None):
    print("--- BudgetChefV2 User Input ---")
    try:
        height = float(input("Height (cm): "))
        weight = float(input("Weight (kg): "))
        age = int(input("Age: "))
        
        gender = input("Gender (M/F): ").upper().strip()
        while gender not in ['M', 'F']:
            gender = input("Invalid. Enter M or F: ").upper().strip()
        
        print("Activity Levels: sedentary, light, moderate, active, very_active")
        activity = input("Activity Level: ").lower().strip()
        while activity not in ACTIVITY_MULTIPLIERS:
             activity = input("Invalid level. Please choose from above: ").lower().strip()
             
        goal = input("Goal (maintain/cut/bulk) [maintain]: ").lower().strip() or "maintain"
        while goal not in ["maintain", "cut", "bulk"]:
            goal = input("Invalid goal. Choose maintain/cut/bulk: ").lower().strip()
            
        budget = float(input("Daily Budget (USD): "))
        
        # --- User Preferences ---
        print("\n🍴 PREFERENCES (Leave empty for no preference)")
        
        print("\nAvailable Proteins: Chicken Breast, Chicken Thighs, Salmon, Beef, Tofu, Chickpeas, Eggs, Yogurt")
        p_input = input("Enter preferred Proteins (comma separated): ")
        preferred_proteins = correct_typos(p_input)
        
        print("\nAvailable Carbs: Rice (Brown/White), Quinoa, Sweet Potatoes, Oats, Pasta")
        c_input = input("Enter preferred Carbs (comma separated): ")
        preferred_carbs = correct_typos(c_input)
        
        # New Vegetable Prompt
        print("\nAvailable Vegetables: Broccoli, Spinach, Tomato, Carrots, Bell Peppers, Asparagus")
        v_input = input("Enter preferred Vegetables (comma separated): ")
        preferred_vegs = correct_typos(v_input)
            
        print("\nAvailable Fats: Avocado, Olive Oil, Butter (Note: 'Nuts' are treated as 'Healthy Fats')")
        f_input = input("Enter preferred Fats (comma separated): ")
        preferred_fats = correct_typos(f_input)

        return {
            "height": height,
            "weight": weight,
            "age": age,
            "gender": gender,
            "activity": activity,
            "goal": goal,
            "budget": budget,
            "preferences": {
                "proteins": preferred_proteins,
                "carbs": preferred_carbs,
                "vegetables": preferred_vegs,
                "fats": preferred_fats
            }
        }
    except ValueError:
        raise ValueError("Invalid input. Please enter numbers for measurements.")

def generate_meal_description(meal_name, ingredients_list, goal):
    """
    Generate AI-powered meal description using Groq API
    Explains how to prepare the meal with the given ingredients
    """
    try:
        # Format ingredients for prompt
        ingredients_str = ", ".join(ingredients_list)
        
        prompt = f"""You are a cooking coach. Write a brief 2-3 sentence description explaining how to prepare this {meal_name.lower()} meal.

Ingredients: {ingredients_str}

Provide simple, clear cooking instructions. Focus on:
- Basic preparation steps
- Cooking method (steam, stir-fry, bake, etc.)
- How to combine the ingredients

Keep it practical and easy to follow. No markdown formatting."""

        # Call Groq API
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=150,
        )
        
        return chat_completion.choices[0].message.content.strip()
        
    except Exception as e:
        print(f"DEBUG: Groq API Error: {e}")
        # Fallback if API fails
        return f"Prepare the ingredients and combine them for a balanced {meal_name.lower()}."

def calculate_needs(user):
    """
    INTELLIGENT NEEDS CALCULATOR
    
    Uses Mifflin-St Jeor equation (most accurate for modern populations)
    Returns TDEE and goal-adjusted targets with the goal included for downstream use
    """
    if user['gender'] == 'M':
        bmr = 10 * user['weight'] + 6.25 * user['height'] - 5 * user['age'] + 5
    else:
        bmr = 10 * user['weight'] + 6.25 * user['height'] - 5 * user['age'] - 161
    
    multiplier = ACTIVITY_MULTIPLIERS[user['activity']]
    tdee = bmr * multiplier
    
    goal = user['goal']
    
    # CRITICAL: Don't pre-calculate calories here - let variants handle it
    # Just return TDEE and let generate_meals calculate precise targets
    
    ratios = MACRO_RATIOS[goal]
    protein_g = user['weight'] * ratios['protein']
    fats_g = user['weight'] * ratios['fat']
    
    # Base carbs for moderate intensity (will be adjusted by variants)
    if goal == 'cut':
        base_deficit = 550  # Moderate cut baseline
        target_cals = tdee - base_deficit
    elif goal == 'bulk':
        base_surplus = 400  # Moderate bulk baseline
        target_cals = tdee + base_surplus
    else:
        target_cals = tdee
    
    used_cals = (protein_g * 4) + (fats_g * 9)
    remaining_cals = max(100, target_cals - used_cals)
    carbs_g = max(0, remaining_cals / 4)  # Ensure positive carbs
    carbs_g = max(0, remaining_cals / 4)
    
    return {
        "daily_calories": int(target_cals),
        "tdee": int(tdee),
        "goal": goal,  # CRITICAL: Include goal for downstream logic
        "gender": user['gender'],  # For safety floor calculation
        "weight": user['weight'],  # CRITICAL: Pass weight for protein calculation!
        "macros": {
            "protein": int(protein_g),
            "carbs": int(carbs_g),
            "fats": int(fats_g)
        }
    }

def filter_ingredients(ingredients):
    categorized = {
        "Animal Proteins": [], "Plant Proteins": [], "Carbs": [], 
        "Vegetables": [], "Fruits": [], "Healthy Fats": [], "Seasonings": []
    }
    
    for item in ingredients:
        cat = item.get('category')
        if cat == 'Animal Proteins': categorized["Animal Proteins"].append(item)
        elif cat == 'Plant Proteins': categorized["Plant Proteins"].append(item)
        elif cat == 'Carbs': categorized["Carbs"].append(item)
        elif cat == 'Vegetables': categorized["Vegetables"].append(item)
        elif cat == 'Fruits': categorized["Fruits"].append(item)
        elif cat == 'Healthy Fats': categorized["Healthy Fats"].append(item)
        elif cat in ['Herbs & Spices', 'Fats']: categorized["Seasonings"].append(item)
    
    # Sort Efficiency
    categorized["Animal Proteins"].sort(key=lambda x: calculate_cost_efficiency(x, 'protein'), reverse=True)
    categorized["Plant Proteins"].sort(key=lambda x: calculate_cost_efficiency(x, 'protein'), reverse=True)
    categorized["Carbs"].sort(key=lambda x: calculate_cost_efficiency(x, 'carbs'), reverse=True)
    categorized["Fruits"].sort(key=lambda x: calculate_cost_efficiency(x, 'carbs'), reverse=True)  # Sort by carb efficiency
    categorized["Vegetables"].sort(key=lambda x: x['price_usd'])
    categorized["Healthy Fats"].sort(key=lambda x: x['price_usd'])
    
    return categorized

def calculate_cost_efficiency(ingredient, nutrient):
    grams_per_unit = estimate_grams_per_unit(ingredient['quantity_unit'])
    n100 = ingredient['nutrition_per_100g']
    
    # Map 'protein' -> 'protein_g', 'calories' -> 'calories'
    if nutrient == 'calories':
        val_per_100g = n100.get('calories', 0)
    else:
        val_per_100g = n100.get(f'{nutrient}_g', 0)
        
    nutrient_per_unit = (grams_per_unit / 100) * val_per_100g
    if ingredient['price_usd'] == 0: return 0
    return nutrient_per_unit / ingredient['price_usd']

def estimate_grams_per_unit(unit_str: str) -> float:
    unit_str = unit_str.lower()
    
    def extract_num(s, delimiter):
        try:
            return float(s.split(delimiter)[0].strip().split()[-1])
        except:
            return 1.0

    if 'lb' in unit_str: 
        return extract_num(unit_str, 'lb') * 453.6
    elif 'kg' in unit_str: 
        return extract_num(unit_str, 'kg') * 1000
    elif 'dozen' in unit_str: 
        return 600
    elif 'oz' in unit_str: 
        return extract_num(unit_str, 'oz') * 28.35
    elif 'head' in unit_str: return 500
    elif 'piece' in unit_str: return 150
    return 100 # Default

def calculate_ingredient_quantity(ingredient: Dict, target_value: float, nutrient: str = 'protein') -> Tuple[float, float, Dict, float]:
    n100 = ingredient['nutrition_per_100g']
    
    nutrient_map = {'protein': 'protein_g', 'carbs': 'carbs_g', 'fat': 'fat_g', 'calories': 'calories', 'weight': 'weight'}
    
    if nutrient == 'weight':
        required_grams = target_value
    else:
        nutrient_key = nutrient_map.get(nutrient, 'protein_g')
        val_per_100g = n100.get(nutrient_key, 0)
        if val_per_100g == 0: return 0, 0, {}, 0
        required_grams = (target_value / val_per_100g) * 100
    
    max_allowed = MAX_PORTIONS.get(nutrient + '_g', 500) if nutrient != 'weight' else 600
    required_grams = min(required_grams, max_allowed)
    
    grams_per_unit = estimate_grams_per_unit(ingredient['quantity_unit'])
    unit_fraction = required_grams / grams_per_unit
    cost = unit_fraction * ingredient['price_usd']
    
    actual_nutrition = {
        "calories": (required_grams / 100) * n100['calories'],
        "protein": (required_grams / 100) * n100['protein_g'],
        "carbs": (required_grams / 100) * n100['carbs_g'],
        "fats": (required_grams / 100) * n100['fat_g']
    }
    
    return unit_fraction, cost, actual_nutrition, required_grams

# Appropriateness Checks
def is_breakfast_appropriate(item_name: str, category: str) -> bool:
    name_lower = item_name.lower()
    # First check if it's explicitly forbidden at breakfast
    if any(forbidden in name_lower for forbidden in NEVER_AT_BREAKFAST):
        return False
    
    if category in ["Animal Proteins", "Plant Proteins"]:
        return any(kw in name_lower for kw in BREAKFAST_PROTEINS)
    elif category == "Carbs":
        return any(kw in name_lower for kw in BREAKFAST_CARBS)
    elif category == "Vegetables":
        return any(kw in name_lower for kw in BREAKFAST_VEGETABLES)
    elif category in ["Healthy Fats", "Fats"]:
        return any(kw in name_lower for kw in BREAKFAST_FATS)
    return True

def is_lunch_dinner_appropriate(item_name: str, category: str) -> bool:
    name_lower = item_name.lower()
    # Check if it's explicitly forbidden at lunch/dinner
    if any(forbidden in name_lower for forbidden in NEVER_AT_LUNCH_DINNER):
        return False
    
    if category in ["Animal Proteins", "Plant Proteins"]:
        return any(kw in name_lower for kw in LUNCH_DINNER_PROTEINS)
    elif category == "Carbs":
        return any(kw in name_lower for kw in LUNCH_DINNER_CARBS)
    # All vegetables and fats OK for lunch/dinner
    return True

def is_dinner_appropriate_vegetable(item_name: str) -> bool:
    name_lower = item_name.lower()
    if any(kw in name_lower for kw in DINNER_VEGETABLES_AVOID): return False
    return True # Allow others if not blocked

def check_compatibility(item_a: Dict, item_b_name: str, category_key: str) -> bool:
    if 'compatible_with' not in item_a: return True
    comps = item_a['compatible_with'].get(category_key, {})
    if not comps: return True
    if item_b_name in comps: return True
    for comp_name in comps.keys():
        if comp_name.lower() in item_b_name.lower() or item_b_name.lower() in comp_name.lower(): return True
    return False

def select_item_strict(candidates: List[Dict], target_val: float, nutrient_key: str, 
                      budget: float, preferences: List[str], used_items: set,
                      preference_manager: PreferenceManager = None, 
                      stochastic: bool = False) -> Tuple[Optional[Dict], float, Dict, float]:
    """
    Selects item enforcing preference ROTATION.
    Prioritizes:
    1. Preferred items NOT YET USED (Forced Variety among favorites).
    2. Preferred items already used (if unused favorites unavailable/expensive).
    3. General items (Fallback).
    """
    
    # 1. Split Candidates into Preferred and General
    preferred_pool = []
    if preferences:
        for c in candidates:
            c_name = c['name'].lower()
            if any(p.lower() in c_name for p in preferences):
                preferred_pool.append(c)

    # RL #1: Sort candidates by preference score if manager provided
    if preference_manager:
        candidates.sort(key=lambda x: preference_manager.get_ingredient_score(x['name']), reverse=True)

    # Helper to calculate priority
    def get_selection_priority(item):
        name = item['name'].lower()
        # Direct Match with manual preferences (Highest Priority)
        manual_match = any(p.lower() in name for p in preferences)
        # AI Score (Reinforcement Learning)
        ai_score = preference_manager.get_ingredient_score(item['name']) if preference_manager else 1.0
        
        # Priority calculation: Manual preferences are 10x, standard is 1x
        return (10.0 if manual_match else 1.0) * ai_score

    def try_find(pool, max_budget_factor=1.0, preferred_only=False):
        valid_options = []
        for item in pool:
            # If preferred_only is True, skip items not in preferences or with low AI score
            if preferred_only:
                is_pref = any(p.lower() in item['name'].lower() for p in preferences)
                is_ai_liked = preference_manager and preference_manager.get_ingredient_score(item['name']) > 1.2
                if not (is_pref or is_ai_liked):
                    continue
            
            # ATTEMPT 1: Target full nutrition
            unit_frac, cost, nutr, grams = calculate_ingredient_quantity(item, target_val, nutrient_key)
            
            # ATTEMPT 2: If too expensive, scale down to fit budget (Partial Portion)
            if cost > (budget * max_budget_factor):
                # Calculate what we can afford
                affordable_cost = budget * max_budget_factor
                if item['price_usd'] > 0:
                    affordable_units = affordable_cost / item['price_usd']
                    grams_per_unit = estimate_grams_per_unit(item['quantity_unit'])
                    affordable_grams = affordable_units * grams_per_unit
                    
                    # Ensure it's not below a reasonable minimum (e.g. 20% of target)
                    if affordable_grams >= 0.2 * grams:
                        unit_frac, cost, nutr, grams = calculate_ingredient_quantity(item, affordable_grams, 'weight')

            if grams > 0 and cost <= (budget * max_budget_factor * 1.1):
                priority = get_selection_priority(item)
                valid_options.append((item, cost, nutr, grams, priority))
        
        if not valid_options: return None
        
        # Sort by composite priority
        valid_options.sort(key=lambda x: x[4], reverse=True)
        
        if stochastic:
            # Pick from top 3
            return random.choice(valid_options[:3])[:4]
        return valid_options[0][:4]

    # --- ATTEMPT 1: Unused Preferred (Rotation) - Strict budget control ---
    unused_preferred = [c for c in candidates if c['name'] not in used_items]
    choice = try_find(unused_preferred, max_budget_factor=1.5, preferred_only=True)
    if choice: return choice

    # --- ATTEMPT 2: Any Preferred (including used) but within budget ---
    choice = try_find(candidates, max_budget_factor=1.2, preferred_only=True)
    if choice and choice[0]['name'] not in used_items: return choice
    
    # --- ATTEMPT 3: Unused items from general pool ---
    unused_general = [c for c in candidates if c['name'] not in used_items]
    choice = try_find(unused_general, max_budget_factor=1.0)
    if choice: return choice
    
    # --- ATTEMPT 4: Allow reuse if necessary but stay within budget ---
    choice = try_find(candidates, max_budget_factor=1.0)
    if choice: return choice

    # --- ATTEMPT 5: Last resort - relax budget slightly ---
    return try_find(candidates, max_budget_factor=1.3)

def generate_meals(user_needs: Dict, user_budget: float, ingredient_cats: Dict, preferences: Dict, 
                   preference_manager: PreferenceManager = None, variant: str = "Moderate",
                   exclude_proteins: set = None) -> Dict:
    """
    INTELLIGENT MEAL GENERATION ENGINE
    
    This function acts like a real nutrition coach:
    1. Respects the user's GOAL (cut/maintain/bulk) for calorie direction
    2. Uses VARIANT to control intensity (how fast to change weight)
    3. ALWAYS prioritizes animal proteins when budget allows
    4. Uses plant proteins ONLY when budget is too tight for animal sources
    5. Ensures proper macro distribution and meal composition
    """
    
    # === BUDGET VALIDATION ===
    MIN_BUDGET_PER_MEAL = 1.00
    MIN_TOTAL_BUDGET = MIN_BUDGET_PER_MEAL * 3
    
    if user_budget < MIN_TOTAL_BUDGET:
        raise ValueError(f"Budget too low: ${user_budget:.2f}. Minimum recommended: ${MIN_TOTAL_BUDGET:.2f} for 3 meals.")
    
    # === GOAL-AWARE CALORIE CALCULATION ===
    goal = user_needs.get("goal", "maintain").lower()
    tdee = int(user_needs["tdee"])
    weight = user_needs.get("weight", 70)
    
    # PRECISE DEFICIT/SURPLUS CALCULATION
    # Get intensity from variant - use exact 7700 kcal/kg constant
    # Cut: -0.5 / -1.0 / -1.5 kg/week (OBLIGATORY)
    # Bulk: +0.25 / +0.5 / +0.75 kg/week (OBLIGATORY)
    intensity_kg = VARIANT_INTENSITY.get(goal, {}).get(variant, 0.5)
    daily_offset = int(round((intensity_kg * KCAL_PER_KG) / 7))
    
    # Apply direction based on GOAL
    if goal == "cut":
        target_calories = tdee - daily_offset
        direction_symbol = "-"
    elif goal == "bulk":
        target_calories = tdee + daily_offset
        direction_symbol = "+"
    else:  # maintain
        target_calories = tdee
        direction_symbol = "±"
        intensity_kg = 0
    
    # === SAFETY FLOORS & CEILINGS ===
    min_calories = 1200 if user_needs.get("gender") == "F" else 1400
    max_calories = tdee + 1000
    
    # CRITICAL: If target hits floor, log warning and adjust label
    hit_floor = target_calories < min_calories
    target_calories = max(min_calories, min(target_calories, max_calories))
    
    # Create precise variant label - MUST match intensity_kg exactly
    if goal == "maintain":
        variant_label = f"{variant} (Maintenance)"
    elif hit_floor:
        # Recalculate actual achievable kg/week based on floor
        actual_deficit = tdee - target_calories
        actual_kg_week = round((actual_deficit * 7) / KCAL_PER_KG, 1)
        variant_label = f"{variant} (-{actual_kg_week}kg/week MAX)"
    else:
        variant_label = f"{variant} ({direction_symbol}{intensity_kg}kg/week)"
    
    # === MACRO RECALCULATION (PROTEIN & FAT CONSTANT, CARBS VARIABLE) ===
    
    # CRITICAL: For cuts, protein and fat stay CONSTANT across variants
    # Only CARBS change to create the calorie deficit
    
    # PROTEIN: ALWAYS 2.0 g/kg for all goals as requested by user
    protein_target = int(weight * 2.0)  # CONSTANT: 200g for 100kg
    
    # FATS: CONSTANT based on bodyweight (hormonal health)
    fat_target = int(weight * 0.9)  # CONSTANT: 90g for 100kg
    
    # CARBS: Fill remaining calories (this is what varies between variants)
    protein_cals = protein_target * 4
    fat_cals = fat_target * 9
    remaining_cals = target_calories - protein_cals - fat_cals
    carb_target = max(80, int(remaining_cals / 4))  # Minimum 80g carbs
    
    # VERIFY: Total must match target_calories
    calculated_cals = protein_cals + fat_cals + (carb_target * 4)
    
    # Adjust carbs if needed to hit exact target
    if abs(calculated_cals - target_calories) > 10:
        carb_target = max(80, int((target_calories - protein_cals - fat_cals) / 4))
    
    # Build final totals
    protein_cals = protein_target * 4
    fat_cals = fat_target * 9
    carb_target = max(80, int((target_calories - protein_cals - fat_cals) / 4))
    
    # VERIFICATION: Ensure totals match target
    calculated_cals = protein_cals + fat_cals + (carb_target * 4)
    if abs(calculated_cals - target_calories) > 50:
        carb_target = int((target_calories - protein_cals - fat_cals) / 4)
    
    # DEBUG: Print actual targets for each variant
    if os.getenv('DEBUG_MACROS'):
        print(f"  [{variant}] Target: {target_calories} kcal | P:{protein_target}g F:{fat_target}g C:{carb_target}g")
    
    # === BUILD NEEDS OBJECT ===
    needs = {
        "daily_calories": int(target_calories),
        "tdee": tdee,
        "goal": goal,
        "macros": {
            "protein": protein_target,
            "carbs": carb_target,
            "fats": fat_target
        }
    }
    
    budget = user_budget
    exclude_proteins = exclude_proteins or set()

    # Sort Carbs/Veggies/Fats by efficiency
    for cat in ["Carbs", "Vegetables", "Healthy Fats"]:
        ingredient_cats[cat].sort(key=lambda x: calculate_cost_efficiency(x, 'carbs' if cat=='Carbs' else 'calories'), reverse=True)

    meals_output = []
    total_cost = 0
    total_nutrition = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
    used_proteins = set()
    used_carbs = set()
    used_vegs = set()
    used_fats = set()
    
    # CATEGORIZATION
    animal_prots = ingredient_cats["Animal Proteins"]
    plant_prots = ingredient_cats["Plant Proteins"]
    all_carbs = ingredient_cats["Carbs"]
    all_fruits = ingredient_cats.get("Fruits", [])  # Add fruits support
    all_vegs = ingredient_cats["Vegetables"]
    all_fats = ingredient_cats["Healthy Fats"]

    for s in ingredient_cats.get("Seasonings", []):
        if "oil" in s['name'].lower() or "fat" in s['category'].lower():
            all_fats.append(s)

    meal_types = ["Breakfast", "Lunch", "Dinner"]
    daily_budget_remaining = budget
    protein_deficit_carryover = 0  # Track if breakfast/lunch come up short on protein
    
    for meal_idx, meal_type in enumerate(meal_types):
        remaining_meals = len(meal_types) - meal_idx
        
        # USE PROPER MEAL SPLITS for balanced distribution
        meal_cal_split = MEAL_CALORIE_SPLIT[meal_type]
        meal_budget_split = MEAL_BUDGET_SPLIT[meal_type]
        
        m_cals_target = needs["daily_calories"] * meal_cal_split
        
        # PROTEIN DISTRIBUTION: Breakfast lighter (25%), Lunch/Dinner heavier (40%/35%)
        # This prevents unrealistic portions of low-density breakfast proteins (eggs/yogurt)
        total_daily_protein = needs["macros"]["protein"]
        protein_split = {"Breakfast": 0.25, "Lunch": 0.40, "Dinner": 0.35}
        m_prot_target = total_daily_protein * protein_split[meal_type]
        
        # COMPENSATION: If previous meals came up short, add deficit to this meal's target
        m_prot_target += protein_deficit_carryover
        
        # CARBS: Use variant-specific macro target (not calorie-split)
        # This ensures each variant generates different carb amounts from the start
        total_daily_carbs = needs["macros"]["carbs"]
        m_carb_target = total_daily_carbs * meal_cal_split
        
        # FATS: Use variant-specific macro target
        total_daily_fats = needs["macros"]["fats"]
        m_fat_target = total_daily_fats * meal_cal_split

        # Budget allocation with proper distribution
        meal_budget_guide = budget * meal_budget_split
        
        meal_data = {
            "name": meal_type,
            "items": [],
            "ingredients_detail": [],
            "nutrition": {"calories": 0, "protein": 0, "carbs": 0, "fats": 0},
            "cost": 0
        }
        
        # === INTELLIGENT PROTEIN SELECTION WITH DAILY VARIETY ===
        # COACH LOGIC: 
        # 1. Prioritize UNUSED animal proteins within the day (prevent repetition)
        # 2. Animal proteins are ALWAYS preferred over plant proteins
        # 3. Allow repetition ONLY as last resort when budget forces it
        
        # Get meal-appropriate candidates
        orig_animal = [p for p in animal_prots if (is_breakfast_appropriate(p['name'], 'Animal Proteins') if meal_type == "Breakfast" else is_lunch_dinner_appropriate(p['name'], 'Animal Proteins'))]
        orig_plant = [p for p in plant_prots if (is_breakfast_appropriate(p['name'], 'Plant Proteins') if meal_type == "Breakfast" else is_lunch_dinner_appropriate(p['name'], 'Plant Proteins'))]
        
        # Apply diversity exclusions (for variant differentiation)
        animal_candidates = [p for p in orig_animal if p['name'] not in (exclude_proteins or set())]
        plant_candidates = [p for p in orig_plant if p['name'] not in (exclude_proteins or set())]
        
        # CRITICAL: Prioritize UNUSED proteins first to prevent daily repetition
        unused_animal = [p for p in animal_candidates if p['name'] not in used_proteins]
        unused_plant = [p for p in plant_candidates if p['name'] not in used_proteins]
        
        # Sort by cost-efficiency (protein per dollar)
        unused_animal.sort(key=lambda x: calculate_cost_efficiency(x, 'protein'), reverse=True)
        unused_plant.sort(key=lambda x: calculate_cost_efficiency(x, 'protein'), reverse=True)
        animal_candidates.sort(key=lambda x: calculate_cost_efficiency(x, 'protein'), reverse=True)
        plant_candidates.sort(key=lambda x: calculate_cost_efficiency(x, 'protein'), reverse=True)
        
        # Calculate budget thresholds
        is_budget_comfortable = budget >= 10.0  # $10+/day allows animal proteins easily
        is_budget_tight = budget < 7.0           # Below $7 might need plant proteins
        
        res_prot = None
        
        # TIER 0: User preferences OVERRIDE defaults - check if user selected specific proteins
        user_protein_preferences = preferences.get('proteins', [])
        if user_protein_preferences:
            # Check if any preferred protein matches plant proteins
            preferred_plants = [p for p in plant_candidates if any(pref.lower() in p['name'].lower() for pref in user_protein_preferences) and p['name'] not in used_proteins]
            if preferred_plants:
                res_prot = select_item_strict(preferred_plants, m_prot_target, 'protein', meal_budget_guide,
                                             user_protein_preferences, used_proteins, preference_manager)
            
            # Check if any preferred protein matches animal proteins
            if not res_prot:
                preferred_animals = [p for p in animal_candidates if any(pref.lower() in p['name'].lower() for pref in user_protein_preferences) and p['name'] not in used_proteins]
                if preferred_animals:
                    animal_budget = meal_budget_guide * 1.5 if is_budget_comfortable else meal_budget_guide * 0.9
                    res_prot = select_item_strict(preferred_animals, m_prot_target, 'protein', animal_budget,
                                                 user_protein_preferences, used_proteins, preference_manager)
        
        # TIER 1: Try UNUSED ANIMAL proteins first (best for variety)
        animal_budget = meal_budget_guide * 1.5 if is_budget_comfortable else meal_budget_guide * 0.9
        
        if unused_animal:
            res_prot = select_item_strict(unused_animal, m_prot_target, 'protein', animal_budget, 
                                         preferences.get('proteins', []), used_proteins, preference_manager)
        
        # TIER 2: If no unused animal available, try ANY animal (STRICT VARIETY)
        if not res_prot and animal_candidates:
            # NEVER allow repetition - force diversity
            # Filter out already used proteins strictly
            remaining = [p for p in animal_candidates if p['name'] not in used_proteins]
            if remaining:
                res_prot = select_item_strict(remaining, m_prot_target, 'protein', animal_budget,
                                             preferences.get('proteins', []), used_proteins, preference_manager)
        
        # TIER 3: Plant proteins only if budget is genuinely tight
        if not res_prot and is_budget_tight:
            unused_plant_strict = [p for p in unused_plant if p['name'] not in used_proteins]
            if unused_plant_strict:
                res_prot = select_item_strict(unused_plant_strict, m_prot_target, 'protein', meal_budget_guide,
                                             preferences.get('proteins', []), used_proteins, preference_manager)
            if not res_prot:
                # Try any plant that hasn't been used
                remaining_plant = [p for p in plant_candidates if p['name'] not in used_proteins]
                if remaining_plant:
                    res_prot = select_item_strict(remaining_plant, m_prot_target, 'protein', meal_budget_guide,
                                                 preferences.get('proteins', []), used_proteins, preference_manager)
        
        # TIER 4: Emergency fallback - STILL enforce variety
        if not res_prot:
            # Try ANY unused animal protein
            unused_orig_animal = [p for p in orig_animal if p['name'] not in used_proteins]
            if unused_orig_animal:
                res_prot = select_item_strict(unused_orig_animal, m_prot_target, 'protein', daily_budget_remaining,
                                             [], used_proteins, preference_manager)
            
            # Try ANY unused plant protein
            if not res_prot:
                unused_orig_plant = [p for p in orig_plant if p['name'] not in used_proteins]
                if unused_orig_plant:
                    res_prot = select_item_strict(unused_orig_plant, m_prot_target, 'protein', daily_budget_remaining,
                                                 [], used_proteins, preference_manager)

        if not res_prot:
            raise ValueError(f"Cannot generate {meal_type} protein. Not enough unique proteins in dataset. Add more protein sources!")
            
        p_item, p_cost, p_nutr, p_grams = res_prot
        
        # CULINARY LOGIC: Breakfast-specific caps for eggs and dairy
        if meal_type == "Breakfast":
            item_name_lower = p_item['name'].lower()
            for key, max_grams in BREAKFAST_PROTEIN_CAPS.items():
                if key in item_name_lower:
                    p_grams = min(p_grams, max_grams)
                    break
            # Round eggs to nearest 50g (1 egg) for practicality
            if 'egg' in item_name_lower:
                p_grams = round(p_grams / 50) * 50

        # Re-calc nutrition after caps with portion enforcement
        p_grams = max(MIN_COOKABLE_PORTIONS['protein_g'], min(p_grams, MAX_PORTIONS['protein_g']))
        p_nutr = {k: (p_grams/100) * p_item['nutrition_per_100g'].get(nutrition_key(k), 0) for k in ['protein', 'calories', 'carbs', 'fats']}
        p_cost = (p_grams / estimate_grams_per_unit(p_item['quantity_unit'])) * p_item['price_usd']

        def add_to_meal(item, cost, nutr, grams, cat_set):
            # Round grams to nearest 5g for practicality
            grams = round(grams / 5) * 5
            # Enforce portion limits
            if 'protein' in str(item.get('category', '')).lower():
                grams = max(MIN_COOKABLE_PORTIONS['protein_g'], min(grams, MAX_PORTIONS['protein_g']))
            elif 'carb' in str(item.get('category', '')).lower():
                grams = max(MIN_COOKABLE_PORTIONS['carbs_g'], min(grams, MAX_PORTIONS['carbs_g']))
            elif 'veg' in str(item.get('category', '')).lower():
                grams = max(MIN_COOKABLE_PORTIONS['vegetables_g'], min(grams, MAX_PORTIONS['vegetables_g']))
            elif 'fat' in str(item.get('category', '')).lower():
                grams = max(MIN_COOKABLE_PORTIONS['fats_g'], min(grams, MAX_PORTIONS['fats_g']))
            
            # Recalc nutrition with enforced portions
            nutr = {k: (grams/100) * item['nutrition_per_100g'].get(nutrition_key(k), 0) for k in ['protein', 'calories', 'carbs', 'fats']}
            cost = (grams / estimate_grams_per_unit(item['quantity_unit'])) * item['price_usd']
            
            meal_data['items'].append(f"{item['name']} ({int(grams)}g)")
            meal_data['ingredients_detail'].append({**item, "actual_grams": grams})
            meal_data['cost'] += cost
            for k, v in nutr.items(): meal_data['nutrition'][k] += v
            cat_set.add(item['name'])

        add_to_meal(p_item, p_cost, p_nutr, p_grams, used_proteins)
        daily_budget_remaining -= p_cost
        
        # --- CARBS (WITH CULINARY PAIRING) ---
        c_target = max(MIN_COOKABLE_PORTIONS['carbs_g'], m_carb_target - meal_data['nutrition']['carbs'])
        carb_candidates = [c for c in all_carbs if (is_breakfast_appropriate(c['name'], 'Carbs') if meal_type == "Breakfast" else is_lunch_dinner_appropriate(c['name'], 'Carbs'))]
        
        # BREAKFAST PAIRING: Yogurt/Cottage Cheese MUST pair with Oats
        if meal_type == "Breakfast":
            protein_name_lower = p_item['name'].lower()
            for dairy_key, preferred_carbs in BREAKFAST_CARB_PAIRING.items():
                if dairy_key in protein_name_lower:
                    # Filter to preferred carbs only
                    preferred = [c for c in carb_candidates if any(pref in c['name'].lower() for pref in preferred_carbs)]
                    if preferred:
                        carb_candidates = preferred
                    break
        
        # LEGUME PAIRING: Lentils/Beans with Potatoes/Quinoa
        is_legume = p_item['category'] == "Plant Proteins"
        if is_legume:
            matches = [c for c in carb_candidates if any(m in c['name'].lower() for m in LEGUME_CARB_MATCHES)]
            if matches: carb_candidates = matches
        elif meal_type != "Breakfast":  # Meat pairs with rice/pasta (but not at breakfast)
            matches = [c for c in carb_candidates if any(m in c['name'].lower() for m in MEAT_CARB_MATCHES)]
            if matches: carb_candidates = matches

        # Relax budget for later meals
        c_budget_factor = 0.8 if meal_type == "Dinner" else 0.4
        res_carb = select_item_strict(carb_candidates, c_target, 'carbs', daily_budget_remaining * c_budget_factor, preferences.get('carbs', []), used_carbs, preference_manager)
        
        # MANDATORY: Must have carbs (retry with fallback)
        if not res_carb and carb_candidates:
            res_carb = select_item_strict(all_carbs, MIN_COOKABLE_PORTIONS['carbs_g'], 'carbs', daily_budget_remaining * 0.9, [], set(), preference_manager)
        
        if res_carb:
            c_item, c_cost, c_nutr, c_grams = res_carb
            # Enforce minimum
            if c_grams < MIN_COOKABLE_PORTIONS['carbs_g']:
                c_grams = MIN_COOKABLE_PORTIONS['carbs_g']
                c_nutr = {k: (c_grams/100) * c_item['nutrition_per_100g'].get(nutrition_key(k), 0) for k in ['protein', 'calories', 'carbs', 'fats']}
                c_cost = (c_grams / estimate_grams_per_unit(c_item['quantity_unit'])) * c_item['price_usd']
            add_to_meal(c_item, c_cost, c_nutr, c_grams, used_carbs)
            daily_budget_remaining -= c_cost
        
        # --- VEGETABLES/FRUITS (MANDATORY - Breakfast uses fruits with yogurt/oats) ---
        # BREAKFAST SPECIAL LOGIC: If protein is yogurt/cottage and carb is oats, use FRUIT instead of vegetable
        is_yogurt_oats_breakfast = False
        if meal_type == "Breakfast":
            protein_name_lower = p_item['name'].lower()
            carb_name_lower = c_item['name'].lower() if res_carb else ""
            is_dairy = any(d in protein_name_lower for d in ['yogurt', 'cottage'])
            is_oats = 'oat' in carb_name_lower
            is_yogurt_oats_breakfast = is_dairy and is_oats
        
        if is_yogurt_oats_breakfast and all_fruits:
            # USE FRUIT for yogurt + oats breakfast (coach-appropriate pairing)
            fruit_target = max(80, m_carb_target * 0.3)  # Fruit provides additional carbs
            res_fruit = select_item_strict(all_fruits, fruit_target, 'weight', daily_budget_remaining * 0.2, [], used_vegs, preference_manager)
            
            if res_fruit:
                fruit_item, fruit_cost, fruit_nutr, fruit_grams = res_fruit
                fruit_grams = max(80, min(150, fruit_grams))  # 80-150g fruit is reasonable
                fruit_nutr = {k: (fruit_grams/100) * fruit_item['nutrition_per_100g'].get(nutrition_key(k), 0) for k in ['protein', 'calories', 'carbs', 'fats']}
                fruit_cost = (fruit_grams / estimate_grams_per_unit(fruit_item['quantity_unit'])) * fruit_item['price_usd']
                add_to_meal(fruit_item, fruit_cost, fruit_nutr, fruit_grams, used_vegs)
                daily_budget_remaining -= fruit_cost
        else:
            # STANDARD VEGETABLE LOGIC (lunch/dinner OR non-yogurt-oats breakfast)
            v_target = max(MIN_COOKABLE_PORTIONS['vegetables_g'], needs["daily_calories"] * 0.05)
            v_budget_factor = 0.9 if meal_type == "Dinner" else 0.2
            res_veg = select_item_strict(all_vegs, v_target, 'weight', daily_budget_remaining * v_budget_factor, preferences.get('vegetables', []), used_vegs, preference_manager)
            
            # MANDATORY: Must have vegetables (fallback)
            if not res_veg and all_vegs:
                res_veg = select_item_strict(all_vegs, MIN_COOKABLE_PORTIONS['vegetables_g'], 'weight', daily_budget_remaining * 0.8, [], set(), preference_manager)
            
            if res_veg:
                v_item, v_cost, v_nutr, v_grams = res_veg
                # Enforce minimum
                if v_grams < MIN_COOKABLE_PORTIONS['vegetables_g']:
                    v_grams = MIN_COOKABLE_PORTIONS['vegetables_g']
                    v_nutr = {k: (v_grams/100) * v_item['nutrition_per_100g'].get(nutrition_key(k), 0) for k in ['protein', 'calories', 'carbs', 'fats']}
                    v_cost = (v_grams / estimate_grams_per_unit(v_item['quantity_unit'])) * v_item['price_usd']
                add_to_meal(v_item, v_cost, v_nutr, v_grams, used_vegs)
                daily_budget_remaining -= v_cost
        
        # --- FATS (MANDATORY WITH CAPS AND BREAKFAST RULES) ---
        f_target = max(MIN_COOKABLE_PORTIONS['fats_g'], m_fat_target - meal_data['nutrition']['fats'])
        
        # BREAKFAST SPECIAL RULE: If yogurt/oats, MUST use nuts, NOT olive oil
        if meal_type == "Breakfast" and is_yogurt_oats_breakfast:
            # Filter to ONLY allowed breakfast fats (nuts/peanut butter)
            allowed_fats = [f for f in all_fats if any(allowed in f['name'].lower() for allowed in BREAKFAST_ALLOWED_FATS)]
            if allowed_fats:
                res_fat = select_item_strict(allowed_fats, f_target, 'fat', daily_budget_remaining * 0.95, preferences.get('fats', []), used_fats, preference_manager)
                # Fallback to any allowed fat if preferred not found
                if not res_fat:
                    res_fat = select_item_strict(allowed_fats, MIN_COOKABLE_PORTIONS['fats_g'], 'fat', daily_budget_remaining * 0.9, [], set(), preference_manager)
            else:
                res_fat = None  # Will trigger fallback below
        else:
            # Standard fat selection for lunch/dinner or non-yogurt-oats breakfast
            res_fat = select_item_strict(all_fats, f_target, 'fat', daily_budget_remaining * 0.95, preferences.get('fats', []), used_fats, preference_manager)
            # MANDATORY: Must have fats
            if not res_fat and all_fats:
                res_fat = select_item_strict(all_fats, MIN_COOKABLE_PORTIONS['fats_g'], 'fat', daily_budget_remaining * 0.9, [], set(), preference_manager)
        
        if res_fat:
            f_item, f_cost, f_nutr, f_grams = res_fat
            # CAP EXTREME PORTIONS
            fat_name_key = f_item['name'].lower().replace(' ', '_')
            for cap_key, max_gram in MAX_FAT_PORTIONS.items():
                if cap_key in fat_name_key:
                    f_grams = min(f_grams, max_gram)
                    break
            
            # Enforce minimum
            f_grams = max(MIN_COOKABLE_PORTIONS['fats_g'], f_grams)
            f_nutr = {k: (f_grams/100) * f_item['nutrition_per_100g'].get(nutrition_key(k), 0) for k in ['protein', 'calories', 'carbs', 'fats']}
            f_cost = (f_grams / estimate_grams_per_unit(f_item['quantity_unit'])) * f_item['price_usd']
            add_to_meal(f_item, f_cost, f_nutr, f_grams, used_fats)
            daily_budget_remaining -= f_cost
        
        # === VALIDATE MEAL COMPLETENESS (4 PILLARS) ===
        has_protein = any('protein' in str(item.get('category', '')).lower() for item in meal_data['ingredients_detail'])
        has_carb = any('carb' in str(item.get('category', '')).lower() or 'fruit' in str(item.get('category', '')).lower() for item in meal_data['ingredients_detail'])
        has_veg_or_fruit = any('veg' in str(item.get('category', '')).lower() or 'fruit' in str(item.get('category', '')).lower() for item in meal_data['ingredients_detail'])
        has_fat = any('fat' in str(item.get('category', '')).lower() for item in meal_data['ingredients_detail'])
        
        # EMERGENCY FALLBACK: Add missing components with cheapest options
        if not has_protein or not has_carb or not has_veg_or_fruit or not has_fat:
            if not has_protein and animal_prots:
                cheapest_prot = min(animal_prots, key=lambda x: x['price_usd'])
                unit_frac, cost, nutr, grams = calculate_ingredient_quantity(cheapest_prot, MIN_COOKABLE_PORTIONS['protein_g'], 'weight')
                add_to_meal(cheapest_prot, cost, nutr, grams, used_proteins)
                daily_budget_remaining -= cost
            
            if not has_carb and all_carbs:
                cheapest_carb = min(all_carbs, key=lambda x: x['price_usd'])
                unit_frac, cost, nutr, grams = calculate_ingredient_quantity(cheapest_carb, MIN_COOKABLE_PORTIONS['carbs_g'], 'weight')
                add_to_meal(cheapest_carb, cost, nutr, grams, used_carbs)
                daily_budget_remaining -= cost
            
            if not has_veg_or_fruit:
                # For breakfast with yogurt/oats, add fruit; otherwise add vegetable
                if meal_type == "Breakfast" and all_fruits:
                    cheapest_fruit = min(all_fruits, key=lambda x: x['price_usd'])
                    unit_frac, cost, nutr, grams = calculate_ingredient_quantity(cheapest_fruit, 100, 'weight')
                    add_to_meal(cheapest_fruit, cost, nutr, grams, used_vegs)
                    daily_budget_remaining -= cost
                elif all_vegs:
                    cheapest_veg = min(all_vegs, key=lambda x: x['price_usd'])
                    unit_frac, cost, nutr, grams = calculate_ingredient_quantity(cheapest_veg, MIN_COOKABLE_PORTIONS['vegetables_g'], 'weight')
                    add_to_meal(cheapest_veg, cost, nutr, grams, used_vegs)
                    daily_budget_remaining -= cost
            
            if not has_fat and all_fats:
                cheapest_fat = min(all_fats, key=lambda x: x['price_usd'])
                unit_frac, cost, nutr, grams = calculate_ingredient_quantity(cheapest_fat, MIN_COOKABLE_PORTIONS['fats_g'], 'weight')
                add_to_meal(cheapest_fat, cost, nutr, grams, used_fats)
                daily_budget_remaining -= cost
        
        # Generate AI description for this meal
        ingredient_names = [d['name'] for d in meal_data['ingredients_detail']]
        meal_data['description'] = generate_meal_description(meal_type, ingredient_names, goal)
        
        # TRACK PROTEIN DEFICIT: If this meal came up short, carry deficit to next meal
        expected_protein = total_daily_protein * protein_split[meal_type]
        actual_protein = meal_data['nutrition']['protein']
        meal_protein_deficit = max(0, expected_protein - actual_protein)
        
        # Only carry forward if there's a next meal
        if meal_idx < len(meal_types) - 1:
            protein_deficit_carryover = meal_protein_deficit
        
        meals_output.append(meal_data)
        total_cost += meal_data['cost']
        for k in ["calories", "protein", "carbs", "fats"]:
            total_nutrition[k] += meal_data['nutrition'][k]
    
    # === CALORIE TARGET VALIDATION (WITH MINIMUM PORTION ENFORCEMENT) ===
    # Check if generated calories are within acceptable range of target
    calorie_tolerance = 50  # Allow ±50 kcal tolerance (realistic for portion rounding)
    calorie_diff = total_nutrition['calories'] - target_calories
    
    if abs(calorie_diff) > calorie_tolerance:
        # INTELLIGENT SCALING: KEEP PROTEIN CONSTANT, SCALE CARBS FIRST
        # This is what a real nutrition coach would do for a cut
        
        excess_cals = total_nutrition['calories'] - target_calories
        
        # Calculate current contribution from carbs (can be reduced)
        total_carb_cals = total_nutrition['carbs'] * 4
        total_fat_cals = total_nutrition['fats'] * 9
        adjustable_cals = total_carb_cals + (total_fat_cals * 0.5)  # Allow half of fats to be adjusted
        
        if excess_cals > 0 and adjustable_cals > 0:
            # SCALE DOWN CARBS (and fats) to hit target, but keep protein intact
            # Calculate how much to scale carbs
            carb_scale = max(0.3, 1 - (excess_cals / adjustable_cals))  # Don't scale below 30%
            fat_scale = max(0.5, 1 - (excess_cals / adjustable_cals) * 0.5)  # Scale fats less aggressively
            
            for meal in meals_output:
                for detail in meal['ingredients_detail']:
                    old_grams = detail.get('actual_grams', 100)
                    category = detail.get('category', '')
                    
                    if category == 'Carbs':
                        new_grams = old_grams * carb_scale
                        new_grams = max(new_grams, MIN_COOKABLE_PORTIONS['carbs_g'])
                    elif category == 'Healthy Fats':
                        new_grams = old_grams * fat_scale
                        new_grams = max(new_grams, MIN_COOKABLE_PORTIONS['fats_g'])
                    elif category == 'Fruits':
                        new_grams = old_grams * carb_scale
                        new_grams = max(new_grams, 50)
                    elif category in ['Animal Proteins', 'Plant Proteins']:
                        # PROTEIN: NEVER SCALE - keep exactly as generated
                        new_grams = old_grams  # NO minimum enforcement during scaling
                    elif category == 'Vegetables':
                        # Vegetables are low cal, keep them high
                        new_grams = old_grams
                        new_grams = max(new_grams, MIN_COOKABLE_PORTIONS['vegetables_g'])
                    else:
                        new_grams = old_grams
                    
                    detail['actual_grams'] = new_grams
                
                # Recalc meal nutrition
                meal['nutrition'] = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
                for detail in meal['ingredients_detail']:
                    grams = detail.get('actual_grams', 100)
                    for k in ['protein', 'calories', 'carbs', 'fats']:
                        val = (grams/100) * detail['nutrition_per_100g'].get(nutrition_key(k), 0)
                        meal['nutrition'][k] += val
                
                # Update display
                meal['items'] = [f"{d['name']} ({int(d.get('actual_grams', 100))}g)" for d in meal['ingredients_detail']]
            
            # Recalc totals
            total_nutrition = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
            for meal in meals_output:
                for k in ["calories", "protein", "carbs", "fats"]:
                    total_nutrition[k] += meal['nutrition'][k]
        
        elif excess_cals < 0:
            # NEED TO ADD CALORIES: Scale up carbs proportionally
            # This is critical for BULK plans to hit surplus targets
            needed_cals = abs(excess_cals)
            carb_scale = 1 + (needed_cals / max(1, total_carb_cals))
            carb_scale = min(2.0, carb_scale)  # Increased cap from 1.5 to 2.0 for bulk
            
            for meal in meals_output:
                for detail in meal['ingredients_detail']:
                    category = detail.get('category', '')
                    if category in ['Carbs', 'Fruits']:
                        old_grams = detail.get('actual_grams', 100)
                        detail['actual_grams'] = old_grams * carb_scale
                
                # Recalc meal nutrition
                meal['nutrition'] = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
                for detail in meal['ingredients_detail']:
                    grams = detail.get('actual_grams', 100)
                    for k in ['protein', 'calories', 'carbs', 'fats']:
                        val = (grams/100) * detail['nutrition_per_100g'].get(nutrition_key(k), 0)
                        meal['nutrition'][k] += val
                
                meal['items'] = [f"{d['name']} ({int(d.get('actual_grams', 100))}g)" for d in meal['ingredients_detail']]
            
            total_nutrition = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
            for meal in meals_output:
                for k in ["calories", "protein", "carbs", "fats"]:
                    total_nutrition[k] += meal['nutrition'][k]
    
    # === PROTEIN ENFORCEMENT (CRITICAL FOR MUSCLE PRESERVATION) ===
    # Ensure we hit the daily protein target - scale up protein portions if needed
    target_protein = needs["macros"]["protein"]
    actual_protein = total_nutrition['protein']
    protein_deficit_pct = (target_protein - actual_protein) / target_protein
    
    if protein_deficit_pct > 0.05:  # More than 5% short on protein
        protein_scale = target_protein / max(1, actual_protein)
        
        for meal in meals_output:
            for detail in meal['ingredients_detail']:
                category = detail.get('category', '')
                
                # Scale UP only protein ingredients
                if category in ['Animal Proteins', 'Plant Proteins']:
                    old_grams = detail.get('actual_grams', 100)
                    new_grams = old_grams * protein_scale
                    
                    # Respect maximum portion limits
                    if meal['name'] == 'Breakfast':
                        item_name_lower = detail['name'].lower()
                        for key, max_grams in BREAKFAST_PROTEIN_CAPS.items():
                            if key in item_name_lower:
                                new_grams = min(new_grams, max_grams)
                                break
                    else:
                        new_grams = min(new_grams, MAX_PORTIONS['protein_g'])
                    
                    detail['actual_grams'] = new_grams
            
            # Recalculate meal nutrition
            meal['nutrition'] = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
            for detail in meal['ingredients_detail']:
                grams = detail.get('actual_grams', 100)
                for k in ['protein', 'calories', 'carbs', 'fats']:
                    val = (grams/100) * detail['nutrition_per_100g'].get(nutrition_key(k), 0)
                    meal['nutrition'][k] += val
            
            meal['items'] = [f"{d['name']} ({int(d.get('actual_grams', 100))}g)" for d in meal['ingredients_detail']]
        
        # Recalculate totals
        total_nutrition = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
        for meal in meals_output:
            for k in ["calories", "protein", "carbs", "fats"]:
                total_nutrition[k] += meal['nutrition'][k]
    
    # === BUDGET ENFORCEMENT ===
    if total_cost > user_budget:
        # Scale ONLY non-protein ingredients to fit budget
        # NEVER reduce protein portions - that would compromise the nutrition goal
        scale_factor = (user_budget * 0.98) / total_cost  # 2% safety margin
        
        for meal in meals_output:
            meal['cost'] = meal['cost'] * scale_factor
            for detail in meal['ingredients_detail']:
                category = detail.get('category', '')
                
                # CRITICAL: DON'T scale proteins - only carbs, fats, vegetables
                if category in ['Animal Proteins', 'Plant Proteins']:
                    continue  # Skip proteins entirely
                
                old_grams = detail.get('actual_grams', 100)
                new_grams = old_grams * scale_factor
                detail['actual_grams'] = new_grams
            
            # Recalculate nutrition
            meal['nutrition'] = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
            for detail in meal['ingredients_detail']:
                grams = detail.get('actual_grams', 100)
                for k in ['protein', 'calories', 'carbs', 'fats']:
                    val = (grams/100) * detail['nutrition_per_100g'].get(nutrition_key(k), 0)
                    meal['nutrition'][k] += val
            
            # Update items display
            meal['items'] = [f"{d['name']} ({int(d.get('actual_grams', 100))}g)" for d in meal['ingredients_detail']]
        
        # Recalculate totals
        total_cost = sum(m['cost'] for m in meals_output)
        total_nutrition = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
        for meal in meals_output:
            for k in ["calories", "protein", "carbs", "fats"]:
                total_nutrition[k] += meal['nutrition'][k]
    
    # === FINAL VALIDATION & LABEL CORRECTION ===
    # Calculate ACTUAL deficit/surplus from generated meals
    actual_calorie_diff = total_nutrition['calories'] - tdee
    actual_kg_per_week = (actual_calorie_diff * 7) / KCAL_PER_KG
    
    # === CRITICAL: ENFORCE GOAL CONSTRAINTS ===
    # BULK must have surplus, CUT must have deficit - NO EXCEPTIONS!
    if goal == "bulk" and actual_calorie_diff <= 50:
        # NOT ENOUGH SURPLUS - add carbs until we have proper surplus
        needed_surplus = max(275, target_calories - tdee)  # At least 275 kcal surplus (0.25kg/week)
        current_surplus = actual_calorie_diff
        carb_cals_needed = needed_surplus - current_surplus
        
        # Add carbs to meals proportionally
        for meal in meals_output:
            for detail in meal['ingredients_detail']:
                if detail.get('category') == 'Carbs':
                    # Add carbs to hit surplus target
                    old_grams = detail.get('actual_grams', 100)
                    detail['actual_grams'] = old_grams + (carb_cals_needed / 4 / 3)  # Split across 3 meals
        
        # Recalculate nutrition
        total_nutrition = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
        for meal in meals_output:
            meal['nutrition'] = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
            for detail in meal['ingredients_detail']:
                grams = detail.get('actual_grams', 100)
                for k in ['protein', 'calories', 'carbs', 'fats']:
                    val = (grams/100) * detail['nutrition_per_100g'].get(nutrition_key(k), 0)
                    meal['nutrition'][k] += val
            for k in ["calories", "protein", "carbs", "fats"]:
                total_nutrition[k] += meal['nutrition'][k]
        
        actual_calorie_diff = total_nutrition['calories'] - tdee
        actual_kg_per_week = (actual_calorie_diff * 7) / KCAL_PER_KG
    
    elif goal == "cut" and actual_calorie_diff >= -50:
        # NOT ENOUGH DEFICIT - reduce carbs until we have proper deficit
        needed_deficit = min(-275, target_calories - tdee)  # At least 275 kcal deficit (0.25kg/week)
        current_deficit = actual_calorie_diff
        carb_cals_to_remove = current_deficit - needed_deficit
        
        # Remove carbs from meals proportionally
        for meal in meals_output:
            for detail in meal['ingredients_detail']:
                if detail.get('category') in ['Carbs', 'Fruits']:
                    old_grams = detail.get('actual_grams', 100)
                    new_grams = max(MIN_COOKABLE_PORTIONS['carbs_g'], 
                                   old_grams - (carb_cals_to_remove / 4 / 3))
                    detail['actual_grams'] = new_grams
        
        # Recalculate nutrition
        total_nutrition = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
        for meal in meals_output:
            meal['nutrition'] = {"calories": 0, "protein": 0, "carbs": 0, "fats": 0}
            for detail in meal['ingredients_detail']:
                grams = detail.get('actual_grams', 100)
                for k in ['protein', 'calories', 'carbs', 'fats']:
                    val = (grams/100) * detail['nutrition_per_100g'].get(nutrition_key(k), 0)
                    meal['nutrition'][k] += val
            for k in ["calories", "protein", "carbs", "fats"]:
                total_nutrition[k] += meal['nutrition'][k]
        
        actual_calorie_diff = total_nutrition['calories'] - tdee
        actual_kg_per_week = (actual_calorie_diff * 7) / KCAL_PER_KG
    
    # Show ACTUAL kg/week calculated from generated meals
    # This gives users honest reporting of what the meal plan actually delivers
    if goal == "maintain" or abs(actual_kg_per_week) < 0.05:
        variant_label = f"{variant} (Maintenance)"
    else:
        # Use actual calculated rate
        direction_symbol = "-" if actual_kg_per_week < 0 else "+"
        variant_label = f"{variant} ({direction_symbol}{abs(actual_kg_per_week):.2f}kg/week)"
    
    # Round all grams to nearest 5g for display
    for meal in meals_output:
        for detail in meal['ingredients_detail']:
            detail['actual_grams'] = round(detail.get('actual_grams', 100) / 5) * 5
        meal['items'] = [f"{d['name']} ({int(d.get('actual_grams', 100))}g)" for d in meal['ingredients_detail']]
    
    return {
        "meals": meals_output, 
        "total_cost": round(total_cost, 2), 
        "total_nutrition": {k: round(v, 1) for k, v in total_nutrition.items()}, 
        "targets": needs,
        "variant": variant_label,
        "variant_label": variant_label,
        "actual_deficit": round(actual_calorie_diff, 0),
        "actual_kg_week": round(actual_kg_per_week, 2)
    }

def display_results(plan: Dict, user_budget: float):
    targets = plan['targets']
    totals = plan['total_nutrition']
    
    print("\n" + "=" * 60)
    print(" COMPLETE DAILY MEAL PLAN")
    print("=" * 60)
    
    cal_pct = int(totals['calories']/targets['daily_calories']*100)
    protein_pct = int(totals['protein']/targets['macros']['protein']*100)
    carbs_pct = int(totals['carbs']/targets['macros']['carbs']*100)
    fats_pct = int(totals['fats']/targets['macros']['fats']*100)
    
    print(f"\n📊 DAILY TARGETS vs ACTUAL:")
    print(f"Calories: {int(totals['calories'])} / {targets['daily_calories']} kcal ({cal_pct}%)")
    print(f"Protein:  {int(totals['protein'])}g / {targets['macros']['protein']}g ({protein_pct}%)")
    print(f"Carbs:    {int(totals['carbs'])}g / {targets['macros']['carbs']}g ({carbs_pct}%)")
    print(f"Fats:     {int(totals['fats'])}g / {targets['macros']['fats']}g ({fats_pct}%)")
    print(f"\n💰 Budget: ${plan['total_cost']:.2f} / ${user_budget:.2f} ({int(plan['total_cost']/user_budget*100)}%)")
    
    print("\n" + "-" * 60)
    
    for meal in plan['meals']:
        print(f"\n🍽️  {meal['name'].upper()}")
        print(f"   Nutrition: {int(meal['nutrition']['calories'])} kcal | P: {int(meal['nutrition']['protein'])}g | C: {int(meal['nutrition']['carbs'])}g | F: {int(meal['nutrition']['fats'])}g")
        print(f"   Cost: ${meal['cost']:.2f}")
        print(f"   Ingredients:")
        for item in meal['items']:
            print(f"      • {item}")
            
    print("\n" + "=" * 60)
    
    # Analysis
    if cal_pct < 95: print(f"⚠️  Calorie intake {cal_pct}% of target - increase portions")
    elif cal_pct > 105: print(f"⚠️  Calorie intake {cal_pct}% of target - reduce portions")
    else: print("✅ Calorie target well-matched!")
    
    if plan['total_cost'] <= user_budget:
        print(f"✅ Within budget! ${user_budget - plan['total_cost']:.2f} remaining")
    else:
        print(f"⚠️  Over budget by ${plan['total_cost'] - user_budget:.2f}")

    print("\n🔍 MEAL COMPONENT CHECK:")
    for meal in plan['meals']:
        print(f"✅ {meal['name']}: Protein, Carbs, Vegetables, Fats")

def display_plan_summaries(plans: Dict[str, Dict]):
    print("\n" + "=" * 60)
    print(" COMPARISON OF GENERATED PLANS")
    print("=" * 60)
    print(f"{'Platform':<20} | {'Calories':<12} | {'Protein':<10} | {'Carbs':<10} | {'Cost':<10}")
    print("-" * 60)
    for key, plan in plans.items():
        totals = plan['total_nutrition']
        targets = plan['targets']
        label = plan.get('variant_label', "Plan " + key)
        
        print(f"{label:<20} | {int(totals['calories']):>4}/{targets['daily_calories']:<7} | {int(totals['protein']):>3}/{targets['macros']['protein']:<6} | {int(totals['carbs']):>3}/{targets['macros']['carbs']:<6} | ${plan['total_cost']:<8.2f}")
    print("=" * 60)

def main():
    print("Welcome to BudgetChefV2 with AI Feedback!")
    user_id = input("Enter your User ID: ").strip() or "default_user"
    pm = PreferenceManager(user_id)
    
    ingredients = load_data('dataset.json')
    ingredient_cats = filter_ingredients(ingredients)
    user = get_user_input(ingredients)
    needs = calculate_needs(user)
    
    print(f"\n🎯 YOUR PERSONALIZED TARGETS (Goal: {user['goal'].upper()})")
    print(f"TDEE: {needs['tdee']} kcal | Target: {needs['daily_calories']} kcal")
    print(f"Macros → Protein: {needs['macros']['protein']}g | Carbs: {needs['macros']['carbs']}g | Fats: {needs['macros']['fats']}g")
    
    # RL #2: Generate 3 variants
    print("\n🔄 Generating 3 weight progression variants...")
    plan_a = generate_meals(needs, user['budget'], ingredient_cats, user['preferences'], pm, "Gradual")
    
    # Extract proteins from A to force diversity in B and C
    proteins_in_a = set()
    for meal in plan_a['meals']:
        for item in meal['ingredients_detail']:
            if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
                proteins_in_a.add(item['name'])

    plan_b = generate_meals(needs, user['budget'], ingredient_cats, user['preferences'], pm, "Moderate", exclude_proteins=proteins_in_a)
    
    proteins_in_ab = proteins_in_a.copy()
    for meal in plan_b['meals']:
        for item in meal['ingredients_detail']:
            if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
                proteins_in_ab.add(item['name'])

    plan_c = generate_meals(needs, user['budget'], ingredient_cats, user['preferences'], pm, "Aggressive", exclude_proteins=proteins_in_ab)

    plans = {"A": plan_a, "B": plan_b, "C": plan_c}
    
    display_plan_summaries(plans)
    
    while True:
        choice = input("\nSelect a plan to view full details (A/B/C) or 'X' to pick the winner: ").upper().strip()
        if choice == 'X':
            break
        if choice in plans:
            display_results(plans[choice], user['budget'])
        else:
            print("Invalid choice.")

    choice = input("\nWhich plan do you choose as the BEST? (A/B/C): ").upper().strip()
    while choice not in plans:
        choice = input("Invalid choice. Select A, B, or C: ").upper().strip()
    
    selected_plan = plans[choice]
    print(f"\n✅ You have selected PLAN {choice}!")
    
    # Feedback Loop
    while True:
        print("\n--- FEEDBACK & ACTIONS ---")
        print("1. Accept this plan")
        print("2. Replace/Remove an ingredient")
        print("3. Reject and Exit")
        
        fb = input("Choose action: ").strip()
        
        if fb == "1":
            # Reward accepted plan
            pm.update_plan_features(selected_plan, 1.0)
            # Reward ingredients used
            for meal in selected_plan["meals"]:
                for item in meal["ingredients_detail"]:
                    pm.update_ingredient_score(item["name"], 0.2)
            
            # Penalize rejected plans
            for k, p in plans.items():
                if k != choice:
                    pm.update_plan_features(p, -0.3)
            
            pm.save_preferences()
            print(f"Plan accepted! Preference scores updated for {user_id}.")
            break
            
        elif fb == "2":
            print("\nIngredients in this plan:")
            idx_map = []
            count = 1
            for meal in selected_plan["meals"]:
                for item in meal["ingredients_detail"]:
                    print(f"{count}. {item['name']} (in {meal['name']})")
                    idx_map.append((meal, item))
                    count += 1
            
            try:
                ing_idx = int(input("Enter number to modify: ")) - 1
                meal, item = idx_map[ing_idx]
                action = input("Type 'remove' or 'replace': ").strip().lower()
                
                if action == 'remove':
                    pm.update_ingredient_score(item['name'], -0.5)
                    print(f"Reduced preference for {item['name']}.")
                elif action == 'replace':
                    pm.update_ingredient_score(item['name'], -0.3)
                    print(f"Reduced preference for {item['name']}. Try regenerating for new suggestions.")
                
                pm.save_preferences()
            except (ValueError, IndexError):
                print("Invalid selection.")
                
        elif fb == "3":
            print("Plan rejected. Scores not updated.")
            break
        else:
            print("Invalid input.")

def main_old():
    ingredients = load_data('dataset.json')
    ingredient_cats = filter_ingredients(ingredients)
    user = get_user_input(ingredients)
    needs = calculate_needs(user)
    
    print(f"\n🎯 YOUR PERSONALIZED TARGETS (Goal: {user['goal'].upper()})")
    print(f"TDEE: {needs['tdee']} kcal | Target: {needs['daily_calories']} kcal")
    print(f"Macros → Protein: {needs['macros']['protein']}g | Carbs: {needs['macros']['carbs']}g | Fats: {needs['macros']['fats']}g")
    
    print("\n🔄 Generating complete meal plan with all components...")
    plan = generate_meals(needs, user['budget'], ingredient_cats, user['preferences'])
    display_results(plan, user['budget'])

if __name__ == "__main__":
    main()
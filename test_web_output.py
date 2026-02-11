#!/usr/bin/env python3
"""Test to match user's web output"""

from main import load_data, filter_ingredients, calculate_needs, generate_meals
from preference_manager import PreferenceManager

# Load data
ingredients = load_data('dataset.json')
ingredient_cats = filter_ingredients(ingredients)
pm = PreferenceManager("test_user")

# Match user's input: 100kg, 180cm, 30yo, Male, very_active, cutting, $10 budget
user_data = {
    'height': 180,
    'weight': 100,
    'age': 30,
    'gender': 'M',
    'activity': 'very_active',
    'goal': 'cut',
    'budget': 10.0,  # $10 budget as in user's output
    'preferences': {'proteins': [], 'carbs': [], 'vegetables': [], 'fats': []}
}

needs = calculate_needs(user_data)

print("="*70)
print("WEB OUTPUT TEST - Matching User's Configuration")
print("="*70)
print(f"TDEE: {needs['tdee']} kcal")
print()

# DEBUG: Show macro targets for each variant
print("MACRO TARGETS:")
for variant in ["Gradual", "Moderate", "Aggressive"]:
    variant_needs = calculate_needs({**user_data, 'variant': variant})
    print(f"  {variant}: {variant_needs['daily_calories']} kcal | "
          f"P:{variant_needs['macros']['protein']}g | "
          f"F:{variant_needs['macros']['fats']}g | "
          f"C:{variant_needs['macros']['carbs']}g")
print()

# Generate 3 variants like the web app does
plan_a = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], pm, "Gradual")

# Extract proteins from A
proteins_in_a = set()
for meal in plan_a['meals']:
    for item in meal['ingredients_detail']:
        if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
            proteins_in_a.add(item['name'])

plan_b = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], pm, "Moderate", exclude_proteins=proteins_in_a)

proteins_in_ab = proteins_in_a.copy()
for meal in plan_b['meals']:
    for item in meal['ingredients_detail']:
        if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
            proteins_in_ab.add(item['name'])

plan_c = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], pm, "Aggressive", exclude_proteins=proteins_in_ab)

# Display like the web interface
for idx, (plan, label) in enumerate([
    (plan_a, "PLAN A"),
    (plan_b, "PLAN B"),
    (plan_c, "PLAN C")
]):
    print(f"\n{label}")
    print(f"{plan['variant_label']}")
    print(f"CALORIES: {int(plan['total_nutrition']['calories'])}")
    print(f"PROTEIN: {int(plan['total_nutrition']['protein'])}g")
    print(f"FATS: {int(plan['total_nutrition']['fats'])}g")
    print(f"CARBS: {int(plan['total_nutrition']['carbs'])}g")
    print(f"COST: ${plan['total_cost']:.2f}")
    print(f"BUDGET USAGE: {int(plan['total_cost']/user_data['budget']*100)}%")
    
    # Check for protein repetition
    proteins_used = []
    for meal in plan['meals']:
        print(f"\n{meal['name']}:")
        for item in meal['items']:
            print(f"  {item}")
        # Track proteins
        for detail in meal['ingredients_detail']:
            if detail.get('category') in ['Animal Proteins', 'Plant Proteins']:
                proteins_used.append(detail['name'])
    
    # Check for repetition
    if len(proteins_used) != len(set(proteins_used)):
        print(f"\nWARNING: Protein repetition detected in {label}!")
        print(f"   Proteins: {proteins_used}")

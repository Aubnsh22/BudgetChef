#!/usr/bin/env python3
"""Test script to verify meal generation fixes"""

from main import load_data, filter_ingredients, calculate_needs, generate_meals

# Load data
ingredients = load_data('dataset.json')
ingredient_cats = filter_ingredients(ingredients)

# Test user: 100kg, 180cm, 30yo, Male, very_active, cutting, $15 budget
user_data = {
    'height': 180,
    'weight': 100,
    'age': 30,
    'gender': 'M',
    'activity': 'very_active',
    'goal': 'cut',
    'budget': 15.0,
    'preferences': {'proteins': [], 'carbs': [], 'vegetables': [], 'fats': []}
}

needs = calculate_needs(user_data)

print("="*70)
print("MEAL GENERATION TEST - 100kg Male, Very Active, Cutting")
print("="*70)
print(f"TDEE: {needs['tdee']} kcal")
print(f"Weight in needs: {needs.get('weight', 'MISSING!')}")
print()
print("Expected targets:")
print("  Gradual (-0.5 kg/week):   3212 kcal")
print("  Moderate (-1.0 kg/week):  2662 kcal")
print("  Aggressive (-1.5 kg/week): 2112 kcal")
print("  Protein target: 200g (constant across all)")
print()

# Generate plans
print("="*70)
print("GENERATING PLANS...")
print("="*70)

plan_a = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], None, 'Gradual')
print(f"\nPlan A (Gradual):")
print(f"  Calories: {int(plan_a['total_nutrition']['calories'])} kcal")
print(f"  Protein:  {int(plan_a['total_nutrition']['protein'])}g")
print(f"  Carbs:    {int(plan_a['total_nutrition']['carbs'])}g")
print(f"  Fats:     {int(plan_a['total_nutrition']['fats'])}g")
print(f"  Label:    {plan_a['variant_label']}")

plan_b = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], None, 'Moderate')
print(f"\nPlan B (Moderate):")
print(f"  Calories: {int(plan_b['total_nutrition']['calories'])} kcal")
print(f"  Protein:  {int(plan_b['total_nutrition']['protein'])}g")
print(f"  Carbs:    {int(plan_b['total_nutrition']['carbs'])}g")
print(f"  Fats:     {int(plan_b['total_nutrition']['fats'])}g")
print(f"  Label:    {plan_b['variant_label']}")

plan_c = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], None, 'Aggressive')
print(f"\nPlan C (Aggressive):")
print(f"  Calories: {int(plan_c['total_nutrition']['calories'])} kcal")
print(f"  Protein:  {int(plan_c['total_nutrition']['protein'])}g")
print(f"  Carbs:    {int(plan_c['total_nutrition']['carbs'])}g")
print(f"  Fats:     {int(plan_c['total_nutrition']['fats'])}g")
print(f"  Label:    {plan_c['variant_label']}")

# Check meal details for Plan C
print()
print("="*70)
print("PLAN C MEAL DETAILS (checking portions)")
print("="*70)
for meal in plan_c['meals']:
    print(f"\n{meal['name']}:")
    for item in meal['items']:
        print(f"  - {item}")

from main import load_data, filter_ingredients, calculate_needs, generate_meals
from preference_manager import PreferenceManager

# Test 3-variant generation
test_user = {
    "height": 175,
    "weight": 75,
    "age": 25,
    "gender": "M",
    "activity": "moderate",
    "goal": "maintain",
    "budget": 12.0,
    "preferences": {
        "proteins": ["chicken", "eggs"],
        "carbs": ["rice", "oats"],
        "vegetables": ["broccoli", "spinach"],
        "fats": ["olive oil", "avocado"]
    }
}

ingredients = load_data('dataset.json')
cats = filter_ingredients(ingredients)
needs = calculate_needs(test_user)
pm = PreferenceManager("variant_test")

print("=== TESTING 3-VARIANT SYSTEM ===\n")

# Generate Plan A
print("--- PLAN A (Balanced) ---")
plan_a = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "Balanced")

proteins_in_a = set()
for meal in plan_a['meals']:
    print(f"{meal['name']}: ", end="")
    meal_items = []
    for item in meal['ingredients_detail']:
        meal_items.append(item['name'])
        if item['category'] in ['Animal Proteins', 'Plant Proteins']:
            proteins_in_a.add(item['name'])
    print(", ".join(meal_items))
print(f"Cost: ${plan_a['total_cost']:.2f}\n")

# Generate Plan B (excluding Plan A proteins)
print("--- PLAN B (High Protein) ---")
print(f"Excluding proteins from A: {proteins_in_a}")
plan_b = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "High Protein", exclude_proteins=proteins_in_a)

proteins_in_b = set()
for meal in plan_b['meals']:
    print(f"{meal['name']}: ", end="")
    meal_items = []
    for item in meal['ingredients_detail']:
        meal_items.append(item['name'])
        if item['category'] in ['Animal Proteins', 'Plant Proteins']:
            proteins_in_b.add(item['name'])
    print(", ".join(meal_items))
print(f"Cost: ${plan_b['total_cost']:.2f}\n")

# Generate Plan C (excluding A and B proteins)
proteins_in_ab = proteins_in_a.union(proteins_in_b)
print("--- PLAN C (Budget) ---")
print(f"Excluding proteins from A+B: {proteins_in_ab}")
plan_c = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "Budget", exclude_proteins=proteins_in_ab)

for meal in plan_c['meals']:
    print(f"{meal['name']}: ", end="")
    meal_items = []
    for item in meal['ingredients_detail']:
        meal_items.append(item['name'])
    print(", ".join(meal_items))
print(f"Cost: ${plan_c['total_cost']:.2f}\n")

print("=== VARIETY ACROSS PLANS ===")
all_proteins = proteins_in_a.union(proteins_in_b)
all_proteins_c = set()
for meal in plan_c['meals']:
    for item in meal['ingredients_detail']:
        if item['category'] in ['Animal Proteins', 'Plant Proteins']:
            all_proteins_c.add(item['name'])
all_proteins = all_proteins.union(all_proteins_c)

print(f"Total unique proteins used: {len(all_proteins)}")
print(f"Proteins: {all_proteins}")

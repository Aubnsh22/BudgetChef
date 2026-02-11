from main import load_data, filter_ingredients, calculate_needs, generate_meals
from preference_manager import PreferenceManager

# Test for meal variety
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
pm = PreferenceManager("variety_test")

print("=== TESTING MEAL VARIETY ===\n")

for i in range(3):
    print(f"--- PLAN {i+1} ---")
    plan = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "Balanced")
    
    all_ingredients = []
    for meal in plan['meals']:
        print(f"{meal['name']}:")
        for item_detail in meal['ingredients_detail']:
            ingredient_name = item_detail['name']
            print(f"  - {ingredient_name}")
            all_ingredients.append(ingredient_name)
    
    unique_count = len(set(all_ingredients))
    total_count = len(all_ingredients)
    variety_score = (unique_count / total_count) * 100
    
    print(f"\nVariety: {unique_count}/{total_count} unique ({variety_score:.0f}%)")
    print(f"Cost: ${plan['total_cost']:.2f}\n")

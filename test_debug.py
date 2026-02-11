from main import load_data, filter_ingredients, calculate_needs, generate_meals
from preference_manager import PreferenceManager

# Simulate user input matching the error case
test_user = {
    "height": 181,
    "weight": 100,
    "age": 23,
    "gender": "M",
    "activity": "sedentary",
    "goal": "cut",
    "budget": 12.0,
    "preferences": {
        "proteins": [],  # No preferences
        "carbs": [],
        "vegetables": [],
        "fats": []
    }
}

try:
    ingredients = load_data('dataset.json')
    cats = filter_ingredients(ingredients)
    
    print("=== INGREDIENT ANALYSIS ===")
    print(f"Animal Proteins: {len(cats['Animal Proteins'])}")
    print(f"Plant Proteins: {len(cats['Plant Proteins'])}")
    print(f"Carbs: {len(cats['Carbs'])}")
    print(f"Vegetables: {len(cats['Vegetables'])}")
    print(f"Fats: {len(cats['Healthy Fats'])}")
    
    print("\n=== PROTEIN PRICES ===")
    for p in (cats['Animal Proteins'] + cats['Plant Proteins'])[:8]:
        print(f"  {p['name']}: ${p['price_usd']}")
    
    print("\n=== GENERATING MEAL PLAN ===")
    needs = calculate_needs(test_user)
    print(f"Daily needs: {needs['daily_calories']} cal, Protein: {needs['macros']['protein']}g")
    print(f"Budget: ${test_user['budget']}")
    
    pm = PreferenceManager("test_user")
    plan = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "Balanced")
    
    print("\n=== SUCCESS ===")
    print(f"Total cost: ${plan['total_cost']}")
    print(f"Meals generated: {len(plan['meals'])}")
    for meal in plan['meals']:
        print(f"  {meal['name']}: ${meal['cost']:.2f}")
        
except Exception as e:
    print(f"\n=== ERROR ===")
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()

from main import load_data, filter_ingredients, calculate_needs, generate_meals
from preference_manager import PreferenceManager

# Exact profile from the error case
test_user = {
    "height": 181,
    "weight": 100,
    "age": 23,
    "gender": "M",
    "activity": "sedentary",
    "goal": "cut",
    "budget": 12.0,
    "preferences": {
        "proteins": [],
        "carbs": [],
        "vegetables": [],
        "fats": []
    }
}

ingredients = load_data('dataset.json')
cats = filter_ingredients(ingredients)
needs = calculate_needs(test_user)
pm = PreferenceManager("khadija181")

print(f"=== USER PROFILE ===")
print(f"Weight: {test_user['weight']}kg, Goal: {test_user['goal']}, Activity: {test_user['activity']}")
print(f"Required Protein: {needs['macros']['protein']}g (very high for cutting!)")
print(f"Daily Calories: {needs['daily_calories']} kcal")
print(f"Budget: ${test_user['budget']}")
print()

print("=== GENERATING MEAL PLAN ===")
plan = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "Balanced")

print(f"\n✅ SUCCESS! Total: ${plan['total_cost']:.2f} / ${test_user['budget']:.2f}\n")

for meal in plan['meals']:
    print(f"{meal['name']}: ${meal['cost']:.2f}")
    for item in meal['items']:
        print(f"  - {item}")
    print(f"  Nutrition: {int(meal['nutrition']['protein'])}g protein, {int(meal['nutrition']['calories'])} cal")
    print()

print("=== BUDGET BREAKDOWN ===")
breakfast_pct = (plan['meals'][0]['cost'] / test_user['budget']) * 100
lunch_pct = (plan['meals'][1]['cost'] / test_user['budget']) * 100
dinner_pct = (plan['meals'][2]['cost'] / test_user['budget']) * 100

print(f"Breakfast: ${plan['meals'][0]['cost']:.2f} ({breakfast_pct:.1f}% of budget)")
print(f"Lunch: ${plan['meals'][1]['cost']:.2f} ({lunch_pct:.1f}% of budget)")
print(f"Dinner: ${plan['meals'][2]['cost']:.2f} ({dinner_pct:.1f}% of budget)")
print(f"Total: ${plan['total_cost']:.2f} ({(plan['total_cost']/test_user['budget']*100):.1f}% of budget)")
print(f"Remaining: ${test_user['budget'] - plan['total_cost']:.2f}")

print("\n=== SAFETY MARGIN CHECK ===")
print(f"Breakfast should be ≤ 30% of ${test_user['budget']} = ${test_user['budget']*0.30:.2f}")
print(f"Breakfast actual: ${plan['meals'][0]['cost']:.2f} {'✅' if plan['meals'][0]['cost'] <= test_user['budget']*0.30 else '❌ OVER'}")
print(f"Lunch should be ≤ 55% of ${test_user['budget']} = ${test_user['budget']*0.55:.2f}")
cumulative = plan['meals'][0]['cost'] + plan['meals'][1]['cost']
print(f"Breakfast+Lunch actual: ${cumulative:.2f} {'✅' if cumulative <= test_user['budget']*0.55 else '❌ OVER'}")

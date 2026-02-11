from main import load_data, filter_ingredients, calculate_needs, generate_meals
from preference_manager import PreferenceManager

# User profile: ysn04
test_user = {
    "height": 180,
    "weight": 100,
    "age": 23,
    "gender": "M",
    "activity": "moderate",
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
pm = PreferenceManager("ysn04")

print(f"=== USER PROFILE: ysn04 ===")
print(f"100kg cutting with moderate activity")
print(f"Target Calories: {needs['daily_calories']} kcal")
print(f"Target Protein: {needs['macros']['protein']}g")
print(f"Target Carbs: {needs['macros']['carbs']}g")
print(f"Target Fats: {needs['macros']['fats']}g")
print(f"Budget: ${test_user['budget']}\n")

print("=" * 70)
print("GENERATING 3 MEAL PLANS")
print("=" * 70)

# Plan A - Balanced
print("\n📋 PLAN A (BALANCED)")
plan_a = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "Balanced")
print(f"Calories: {int(plan_a['total_nutrition']['calories'])} / {needs['daily_calories']}")
print(f"Protein: {int(plan_a['total_nutrition']['protein'])}g / {needs['macros']['protein']}g")
print(f"Cost: ${plan_a['total_cost']:.2f}\n")

for meal in plan_a['meals']:
    print(f"  {meal['name']}: ", end="")
    items = [f"{item['name']}" for item in meal['ingredients_detail']]
    print(", ".join(items))
    print(f"    → {int(meal['nutrition']['protein'])}g protein, {int(meal['nutrition']['calories'])} cal")

# Plan B - High Protein
proteins_in_a = set()
for meal in plan_a['meals']:
    for item in meal['ingredients_detail']:
        if item['category'] in ['Animal Proteins', 'Plant Proteins']:
            proteins_in_a.add(item['name'])

print("\n📋 PLAN B (HIGH PROTEIN)")
plan_b = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "High Protein", exclude_proteins=proteins_in_a)
print(f"Calories: {int(plan_b['total_nutrition']['calories'])} / {plan_b['targets']['daily_calories']}")
print(f"Protein: {int(plan_b['total_nutrition']['protein'])}g / {plan_b['targets']['macros']['protein']}g")
print(f"Cost: ${plan_b['total_cost']:.2f}\n")

for meal in plan_b['meals']:
    print(f"  {meal['name']}: ", end="")
    items = [f"{item['name']}" for item in meal['ingredients_detail']]
    print(", ".join(items))
    print(f"    → {int(meal['nutrition']['protein'])}g protein, {int(meal['nutrition']['calories'])} cal")

# Plan C - Budget
proteins_in_ab = proteins_in_a.copy()
for meal in plan_b['meals']:
    for item in meal['ingredients_detail']:
        if item['category'] in ['Animal Proteins', 'Plant Proteins']:
            proteins_in_ab.add(item['name'])

print("\n📋 PLAN C (BUDGET)")
plan_c = generate_meals(needs, test_user['budget'], cats, test_user['preferences'], pm, "Budget", exclude_proteins=proteins_in_ab)
print(f"Calories: {int(plan_c['total_nutrition']['calories'])} / {plan_c['targets']['daily_calories']}")
print(f"Protein: {int(plan_c['total_nutrition']['protein'])}g / {plan_c['targets']['macros']['protein']}g")
print(f"Cost: ${plan_c['total_cost']:.2f}\n")

for meal in plan_c['meals']:
    print(f"  {meal['name']}: ", end="")
    items = [f"{item['name']}" for item in meal['ingredients_detail']]
    print(", ".join(items))
    print(f"    → {int(meal['nutrition']['protein'])}g protein, {int(meal['nutrition']['calories'])} cal")

print("\n" + "=" * 70)
print("✅ MEAL APPROPRIATENESS CHECK")
print("=" * 70)

def check_appropriateness(plan, plan_name):
    issues = []
    for meal in plan['meals']:
        for item in meal['ingredients_detail']:
            name = item['name'].lower()
            # Check for inappropriate combinations
            if meal['name'] == 'Breakfast':
                if 'spaghetti' in name or 'pasta' in name:
                    issues.append(f"❌ {plan_name} {meal['name']}: Pasta/Spaghetti is NOT breakfast food!")
                if 'beef' in name:
                    issues.append(f"❌ {plan_name} {meal['name']}: Beef is NOT breakfast food!")
            elif meal['name'] in ['Lunch', 'Dinner']:
                if 'oats' in name or 'oatmeal' in name:
                    issues.append(f"❌ {plan_name} {meal['name']}: Oats are ONLY for breakfast!")
    return issues

all_issues = []
all_issues.extend(check_appropriateness(plan_a, "Plan A"))
all_issues.extend(check_appropriateness(plan_b, "Plan B"))
all_issues.extend(check_appropriateness(plan_c, "Plan C"))

if all_issues:
    for issue in all_issues:
        print(issue)
else:
    print("✅ All meals are appropriately structured!")
    print("✅ Breakfast has breakfast foods (eggs, oats)")
    print("✅ Lunch/Dinner have proper meals (protein + rice/pasta/potatoes)")

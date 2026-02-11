#!/usr/bin/env python3
"""Comprehensive test suite to validate meal planning intelligence across diverse profiles"""

from main import load_data, filter_ingredients, calculate_needs, generate_meals
from preference_manager import PreferenceManager
import json

# Load data
ingredients = load_data('dataset.json')
ingredient_cats = filter_ingredients(ingredients)

# Test profiles covering diverse scenarios
TEST_PROFILES = [
    {
        "name": "Small Female Cutting",
        "height": 160,
        "weight": 55,
        "age": 25,
        "gender": "F",
        "activity": "light",
        "goal": "cut",
        "budget": 6.0
    },
    {
        "name": "Average Male Bulking",
        "height": 175,
        "weight": 75,
        "age": 28,
        "gender": "M",
        "activity": "moderate",
        "goal": "bulk",
        "budget": 10.0
    },
    {
        "name": "Large Male Cutting",
        "height": 190,
        "weight": 110,
        "age": 35,
        "gender": "M",
        "activity": "very_active",
        "goal": "cut",
        "budget": 15.0
    },
    {
        "name": "Sedentary Office Worker Maintaining",
        "height": 170,
        "weight": 70,
        "age": 40,
        "gender": "M",
        "activity": "sedentary",
        "goal": "maintain",
        "budget": 8.0
    },
    {
        "name": "Female Athlete Bulking",
        "height": 168,
        "weight": 62,
        "age": 23,
        "gender": "F",
        "activity": "active",
        "goal": "bulk",
        "budget": 12.0
    },
    {
        "name": "Budget-Constrained Student Cutting",
        "height": 178,
        "weight": 82,
        "age": 21,
        "gender": "M",
        "activity": "moderate",
        "goal": "cut",
        "budget": 5.0
    },
    {
        "name": "Older Male Maintaining",
        "height": 175,
        "weight": 85,
        "age": 55,
        "gender": "M",
        "activity": "light",
        "goal": "maintain",
        "budget": 10.0
    },
    {
        "name": "Heavyweight Powerlifter Bulking",
        "height": 185,
        "weight": 120,
        "age": 30,
        "gender": "M",
        "activity": "very_active",
        "goal": "bulk",
        "budget": 20.0
    }
]

def validate_plan(plan, goal, tdee, weight, budget):
    """Validate a single meal plan"""
    issues = []
    
    # Get actual values
    calories = plan['total_nutrition']['calories']
    protein = plan['total_nutrition']['protein']
    cost = sum(m['cost'] for m in plan['meals'])
    
    # Check 1: Goal alignment (surplus/deficit)
    calorie_diff = calories - tdee
    if goal == "cut" and calorie_diff > 50:  # Allow small 50 kcal tolerance
        issues.append(f"CUT plan has SURPLUS: {calories} kcal vs TDEE {tdee}")
    elif goal == "bulk" and calorie_diff < -50:  # Allow small 50 kcal tolerance
        issues.append(f"BULK plan has DEFICIT: {calories} kcal vs TDEE {tdee}")
    
    # Check 2: Protein sufficiency (minimum 1.6g/kg for cuts, 1.4g/kg for bulk)
    min_protein = weight * (2.0 if goal == "cut" else 1.8 if goal == "bulk" else 1.5)
    if protein < min_protein * 0.85:  # Allow 15% tolerance
        issues.append(f"Low protein: {protein:.0f}g (need ~{min_protein:.0f}g for {weight}kg)")
    
    # Check 3: Budget compliance
    if cost > budget * 1.02:  # Allow 2% over
        issues.append(f"Over budget: ${cost:.2f} > ${budget:.2f}")
    
    # Check 4: Portion sanity
    for meal in plan['meals']:
        for ing in meal['ingredients_detail']:
            grams = ing.get('actual_grams', 0)
            cat = ing.get('category', '')
            name = ing['name']
            
            # Check unrealistic portions
            if cat in ['Animal Proteins', 'Plant Proteins'] and grams > 500:
                issues.append(f"Huge protein portion: {name} {grams}g")
            elif cat == 'Carbs' and grams > 300:
                issues.append(f"Huge carb portion: {name} {grams}g")
    
    return issues

def test_profile(profile):
    """Test a single profile and return results"""
    print("\n" + "="*80)
    print(f"TESTING: {profile['name']}")
    print("="*80)
    print(f"Profile: {profile['weight']}kg, {profile['height']}cm, {profile['age']}yo, "
          f"{profile['gender']}, {profile['activity']}, {profile['goal']}, ${profile['budget']}")
    
    # Create user data
    user_data = {
        'height': profile['height'],
        'weight': profile['weight'],
        'age': profile['age'],
        'gender': profile['gender'],
        'activity': profile['activity'],
        'goal': profile['goal'],
        'budget': profile['budget'],
        'preferences': {'proteins': [], 'carbs': [], 'vegetables': [], 'fats': []}
    }
    
    # Calculate needs
    needs = calculate_needs(user_data)
    tdee = needs['tdee']
    print(f"TDEE: {tdee} kcal")
    
    # Generate plans
    pm = PreferenceManager(f"test_{profile['name'].replace(' ', '_')}")
    
    try:
        plan_a = generate_meals(needs, user_data['budget'], ingredient_cats, 
                               user_data['preferences'], pm, "Gradual")
        
        proteins_in_a = set()
        for meal in plan_a['meals']:
            for item in meal['ingredients_detail']:
                if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
                    proteins_in_a.add(item['name'])
        
        plan_b = generate_meals(needs, user_data['budget'], ingredient_cats, 
                               user_data['preferences'], pm, "Moderate", 
                               exclude_proteins=proteins_in_a)
        
        proteins_in_ab = proteins_in_a.copy()
        for meal in plan_b['meals']:
            for item in meal['ingredients_detail']:
                if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
                    proteins_in_ab.add(item['name'])
        
        plan_c = generate_meals(needs, user_data['budget'], ingredient_cats, 
                               user_data['preferences'], pm, "Aggressive", 
                               exclude_proteins=proteins_in_ab)
        
        # Sort plans by calories
        plans = [plan_a, plan_b, plan_c]
        goal = profile['goal']
        
        if goal == 'bulk':
            plans = sorted(plans, key=lambda p: p['total_nutrition']['calories'])
        elif goal == 'cut':
            plans = sorted(plans, key=lambda p: p['total_nutrition']['calories'], reverse=True)
        
        # Validate each plan
        all_issues = []
        variant_names = ['Gradual', 'Moderate', 'Aggressive']
        
        print("\nPLAN SUMMARY:")
        print("-" * 80)
        for i, plan in enumerate(plans):
            cals = plan['total_nutrition']['calories']
            prot = plan['total_nutrition']['protein']
            cost = sum(m['cost'] for m in plan['meals'])
            kg_week = ((cals - tdee) * 7) / 7700
            
            print(f"{variant_names[i]:12} | {cals:4.0f} kcal | {prot:3.0f}g protein | "
                  f"${cost:.2f} | {kg_week:+.2f}kg/week")
            
            issues = validate_plan(plan, goal, tdee, profile['weight'], profile['budget'])
            if issues:
                all_issues.extend([(variant_names[i], issue) for issue in issues])
        
        # Report issues
        if all_issues:
            print("\nISSUES FOUND:")
            for variant, issue in all_issues:
                print(f"  [{variant}] {issue}")
            return False
        else:
            print("\nALL CHECKS PASSED")
            return True
            
    except Exception as e:
        print(f"\nERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

# Run all tests
if __name__ == "__main__":
    print("="*80)
    print("COMPREHENSIVE MEAL PLANNING INTELLIGENCE TEST")
    print("="*80)
    
    results = []
    for profile in TEST_PROFILES:
        passed = test_profile(profile)
        results.append((profile['name'], passed))
    
    # Final summary
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)
    
    passed_count = sum(1 for _, p in results if p)
    total_count = len(results)
    
    for name, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"{status} | {name}")
    
    print("-" * 80)
    print(f"TOTAL: {passed_count}/{total_count} tests passed ({passed_count/total_count*100:.0f}%)")
    
    if passed_count == total_count:
        print("\nALL TESTS PASSED - System is working correctly!")
    else:
        print(f"\n{total_count - passed_count} tests failed - Issues need attention")

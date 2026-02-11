from preference_manager import PreferenceManager
import os
import json

def test_preference_manager():
    user_id = "test_user"
    if os.path.exists("user_preferences.json"):
        os.remove("user_preferences.json")
    
    pm = PreferenceManager(user_id)
    
    # Test Ingredient Reward Logic
    print("Testing Ingredient Reward Logic...")
    pm.update_ingredient_score("Chicken breast", 0.2)
    pm.update_ingredient_score("Spinach", -0.5)
    
    assert pm.get_ingredient_score("Chicken breast") == 1.2
    assert pm.get_ingredient_score("Spinach") == 0.5
    assert pm.get_ingredient_score("Unknown") == 1.0 # Default
    
    pm.save_preferences()
    
    # Reload and check
    pm2 = PreferenceManager(user_id)
    assert pm2.get_ingredient_score("Chicken breast") == 1.2
    print("✅ Ingredient Reward Logic Passed")
    
    # Test Plan Feature Learning
    print("Testing Plan Feature Learning...")
    plan_mock = {
        "total_nutrition": {"protein": 200, "calories": 2000},
        "total_cost": 15.0,
        "meals": [
            {"name": "Meal 1", "ingredients_detail": [{"name": "Chicken breast"}, {"name": "Rice"}]},
            {"name": "Meal 2", "ingredients_detail": [{"name": "Chicken breast"}, {"name": "Broccoli"}]}
        ]
    }
    
    # Features:
    # avg_calories: 2000 / 2 = 1000
    # protein_ratio: (200 * 4) / 2000 = 0.4
    # repetition: 4 ingredients total - 3 unique = 1
    
    pm.update_plan_features(plan_mock, 1.0)
    features = pm.get_preferred_features()
    
    assert features["avg_calories"] == 1000.0
    assert features["protein_ratio"] == 0.4
    assert features["ingredient_repetition"] == 1.0
    assert features["total_cost"] == 15.0
    assert features["count"] == 1
    
    # Second update (moving average)
    plan_mock2 = {
        "total_nutrition": {"protein": 100, "calories": 2000},
        "total_cost": 10.0,
        "meals": [
            {"name": "Meal 1", "ingredients_detail": [{"name": "Egg"}, {"name": "Oats"}]},
            {"name": "Meal 2", "ingredients_detail": [{"name": "Egg"}, {"name": "Spinach"}]}
        ]
    }
    # protein_ratio: (100 * 4) / 2000 = 0.2
    # Moving average (alpha=0.3): 0.7 * 0.4 + 0.3 * 0.2 = 0.28 + 0.06 = 0.34
    
    pm.update_plan_features(plan_mock2, 1.0)
    features2 = pm.get_preferred_features()
    assert features2["protein_ratio"] == 0.34
    print("✅ Plan Feature Learning Passed")

    # Clean up
    if os.path.exists("user_preferences.json"):
        os.remove("user_preferences.json")

if __name__ == "__main__":
    test_preference_manager()

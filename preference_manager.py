import json
import os
from typing import Dict, List, Any

class PreferenceManager:
    DATA_FILE = "user_preferences.json"

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.preferences = self._load_preferences()

    def _load_preferences(self) -> Dict[str, Any]:
        if os.path.exists(self.DATA_FILE):
            try:
                with open(self.DATA_FILE, 'r') as f:
                    data = json.load(f)
                    return data.get(self.user_id, self._get_default_prefs())
            except Exception:
                return self._get_default_prefs()
        return self._get_default_prefs()

    def _get_default_prefs(self) -> Dict[str, Any]:
        return {
            "ingredient_scores": {},  # name: score
            "preferred_features": {
                "avg_calories": 0.0,
                "protein_ratio": 0.0,
                "ingredient_repetition": 0.0,
                "total_cost": 0.0,
                "count": 0
            },
            "preferred_variant": "Balanced" # Track which variant (A/B/C) the user prefers
        }

    def save_preferences(self):
        data = {}
        if os.path.exists(self.DATA_FILE):
            try:
                with open(self.DATA_FILE, 'r') as f:
                    data = json.load(f)
            except Exception:
                pass
        
        data[self.user_id] = self.preferences
        with open(self.DATA_FILE, 'w') as f:
            json.dump(data, f, indent=4)

    def get_ingredient_score(self, ingredient_name: str) -> float:
        return self.preferences["ingredient_scores"].get(ingredient_name, 1.0)

    def update_ingredient_score(self, ingredient_name: str, reward: float):
        current_score = self.get_ingredient_score(ingredient_name)
        new_score = max(0.0, current_score + reward)
        self.preferences["ingredient_scores"][ingredient_name] = round(new_score, 2)

    def update_plan_features(self, plan: Dict[str, Any], reward: float, variant_label: str = None):
        # We only update features if the plan is accepted (positive reward) or strongly rejected
        # For simplicity, we'll use a moving average on acceptance
        if reward > 0:
            if variant_label:
                self.preferences["preferred_variant"] = variant_label
            
            features = self._extract_features(plan)
            alpha = 0.3 # Learning rate
            pref = self.preferences["preferred_features"]
            
            if pref["count"] == 0:
                for key in features:
                    pref[key] = features[key]
            else:
                for key in features:
                    pref[key] = round((1 - alpha) * pref.get(key, 0.0) + alpha * features[key], 2)
            
            pref["count"] += 1

    def _extract_features(self, plan: Dict[str, Any]) -> Dict[str, float]:
        total_p = plan["total_nutrition"]["protein"]
        total_cals = plan["total_nutrition"]["calories"]
        protein_ratio = (total_p * 4) / total_cals if total_cals > 0 else 0
        
        # Repetition check (ingredients used more than once)
        all_ingredients = []
        for meal in plan["meals"]:
            for item in meal["ingredients_detail"]:
                all_ingredients.append(item["name"])
        
        unique_ingredients = set(all_ingredients)
        repetition_score = len(all_ingredients) - len(unique_ingredients)
        
        return {
            "avg_calories": total_cals / len(plan["meals"]),
            "protein_ratio": protein_ratio,
            "ingredient_repetition": float(repetition_score),
            "total_cost": plan["total_cost"]
        }

    def get_preferred_features(self) -> Dict[str, float]:
        return self.preferences["preferred_features"]

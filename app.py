from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
from main import load_data, filter_ingredients, calculate_needs, generate_meals, correct_typos
from preference_manager import PreferenceManager
from user_manager import UserManager

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Initialize managers
user_manager = UserManager()

# Preload data
INGREDIENTS_FILE = 'dataset.json'
ingredients = load_data(INGREDIENTS_FILE)
ingredient_cats = filter_ingredients(ingredients)

@app.route('/')
def index():
    import random
    ui_ingredients = {
        "proteins": [i['name'] for i in ingredient_cats["Animal Proteins"] + ingredient_cats["Plant Proteins"]],
        "carbs": [i['name'] for i in ingredient_cats["Carbs"]],
        "vegetables": [i['name'] for i in ingredient_cats["Vegetables"]],
        "fats": [i['name'] for i in ingredient_cats["Healthy Fats"] + ingredient_cats.get("Seasonings", []) if "oil" in i['name'].lower() or "fat" in i['category'].lower()]
    }
    
    # Random shuffle for first-time discovery
    for cat in ui_ingredients:
        random.shuffle(ui_ingredients[cat])
    
    # RL #1: Sort by preference score if any user ID is known (omitted for first load)
    return render_template('index.html', ingredients=ui_ingredients)

@app.route('/generate', methods=['POST'])
def generate():
    try:
        data = request.json
        user_id = data.get('user_id', 'default_user')
        pm = PreferenceManager(user_id)
        
        # Handle both string (legacy) and list (new UI) inputs
        def process_prefs(input_data):
            if isinstance(input_data, list):
                return [correct_typos(i)[0] if correct_typos(i) else i for i in input_data]
            return correct_typos(str(input_data))

        user_data = {
            "height": float(data['height']),
            "weight": float(data['weight']),
            "age": int(data['age']),
            "gender": data['gender'],
            "activity": data['activity'],
            "goal": data['goal'],
            "budget": float(data['budget']),
            "preferences": {
                "proteins": process_prefs(data.get('proteins', [])),
                "carbs": process_prefs(data.get('carbs', [])),
                "vegetables": process_prefs(data.get('vegetables', [])),
                "fats": process_prefs(data.get('fats', []))
            }
        }
        
        needs = calculate_needs(user_data)
        goal = data['goal']  # Get goal for context
        
        # Generate 3 variants with DIFFERENT intensities but SAME direction
        # For "cut": all 3 plans are deficits (just different amounts)
        # For "bulk": all 3 plans are surpluses (just different amounts)
        plan_a = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], pm, "Gradual")
        
        # Force diversity in B by excluding ONLY proteins from A (not vegetables)
        proteins_in_a = set()
        for meal in plan_a['meals']:
            for item in meal['ingredients_detail']:
                if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
                    proteins_in_a.add(item['name'])

        plan_b = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], pm, "Moderate", exclude_proteins=proteins_in_a)
        
        # Force diversity in C by excluding proteins from both A and B
        proteins_in_ab = proteins_in_a.copy()
        for meal in plan_b['meals']:
            for item in meal['ingredients_detail']:
                if item.get('category') in ['Animal Proteins', 'Plant Proteins']:
                    proteins_in_ab.add(item['name'])

        plan_c = generate_meals(needs, user_data['budget'], ingredient_cats, user_data['preferences'], pm, "Aggressive", exclude_proteins=proteins_in_ab)
        
        # === POST-GENERATION VALIDATION ===
        # Sort plans by ACTUAL calories to assign correct labels dynamically
        plans = [plan_a, plan_b, plan_c]
        goal = user_data.get('goal', 'maintain').lower()
        tdee = needs['tdee']
        
        # For BULK: Filter out any plans with deficit (below TDEE)
        # For CUT: Filter out any plans with surplus (above TDEE)
        if goal == 'bulk':
            # Only keep plans with surplus (calories > TDEE)
            plans = [p for p in plans if p['total_nutrition']['calories'] > tdee]
            if not plans: # Emergency fallback
                plans = sorted([plan_a, plan_b, plan_c], key=lambda p: p['total_nutrition']['calories'])
            else:
                plans = sorted(plans, key=lambda p: p['total_nutrition']['calories'])
        elif goal == 'cut':
            # Only keep plans with deficit (calories < TDEE)
            plans = [p for p in plans if p['total_nutrition']['calories'] < tdee]
            if not plans: # Emergency fallback
                plans = sorted([plan_a, plan_b, plan_c], key=lambda p: p['total_nutrition']['calories'], reverse=True)
            else:
                plans = sorted(plans, key=lambda p: p['total_nutrition']['calories'], reverse=True)
        # Maintain stays as generated
        
        # Ensure we have at least 3 plans by repeating the closest ones if necessary
        while len(plans) < 3:
            plans.append(plans[-1])
        
        # Re-assign variant labels based on ACTUAL position after sorting
        variant_names = ['Gradual', 'Moderate', 'Aggressive']
        
        for i, plan in enumerate(plans):
            if i < len(variant_names):
                new_label = variant_names[i]
                
                # Calculate ACTUAL kg/week from actual calories in this plan
                actual_calories = plan['total_nutrition']['calories']
                actual_kg_per_week = ((actual_calories - tdee) * 7) / 7700
                
                if goal == 'maintain' or abs(actual_kg_per_week) < 0.05:
                    plan['variant'] = f"{new_label} (Maintenance)"
                    plan['variant_label'] = f"{new_label} (Maintenance)"
                else:
                    direction_symbol = "-" if actual_kg_per_week < 0 else "+"
                    plan['variant'] = f"{new_label} ({direction_symbol}{abs(actual_kg_per_week):.2f}kg/week)"
                    plan['variant_label'] = f"{new_label} ({direction_symbol}{abs(actual_kg_per_week):.2f}kg/week)"
                        
        # Update plan references
        plan_a, plan_b, plan_c = plans[0], plans[1], plans[2]
        
        return jsonify({
            "plans": {
                "A": plan_a,
                "B": plan_b,
                "C": plan_c
            },
            "targets": needs,
            "goal": goal,  # Include goal in response for UI
            "user_id": user_id,
            "has_history": pm.preferences["preferred_features"]["count"] > 0,
            "preferred_variant_label": pm.preferences.get("preferred_variant", "Steady Change")
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 400

@app.route('/feedback', methods=['POST'])
def feedback():
    try:
        data = request.json
        user_id = data['user_id']
        pm = PreferenceManager(user_id)
        
        action = data['action'] # 'accept_plan', 'reject_plan', 'remove_ingredient', 'replace_ingredient'
        
        if action == 'accept_plan':
            plan = data['plan']
            variant_label = data.get('variant_label') # One of 'A', 'B', 'C'
            # Map label back to name
            v_map = {'A': 'Balanced', 'B': 'High Protein', 'C': 'Budget'}
            v_name = v_map.get(variant_label, 'Balanced')
            
            other_plans = data.get('other_plans', [])
            
            pm.update_plan_features(plan, 1.0, variant_label=v_name)
            for meal in plan["meals"]:
                for item in meal["ingredients_detail"]:
                    pm.update_ingredient_score(item["name"], 0.2)
            
            for p in other_plans:
                pm.update_plan_features(p, -0.3)
                
        elif action == 'remove_ingredient':
            ingredient_name = data['ingredient_name']
            pm.update_ingredient_score(ingredient_name, -0.5)
            
        elif action == 'replace_ingredient':
            ingredient_name = data['ingredient_name']
            pm.update_ingredient_score(ingredient_name, -0.3)
            
        pm.save_preferences()
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/scores/<user_id>', methods=['GET'])
def get_scores(user_id):
    try:
        pm = PreferenceManager(user_id)
        return jsonify(pm.preferences.get("ingredient_scores", {}))
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# ============================================================================
# USER AUTHENTICATION ENDPOINTS
# ============================================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.json
        email = data.get('email', '')
        password = data.get('password', '')
        name = data.get('name', '')
        
        user, error = user_manager.register(email, password, name)
        
        if error:
            return jsonify({"error": error}), 400
        
        return jsonify({
            "success": True,
            "user": user,
            "message": "Account created successfully!"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.json
        email = data.get('email', '')
        password = data.get('password', '')
        
        user, error = user_manager.login(email, password)
        
        if error:
            return jsonify({"error": error}), 401
        
        return jsonify({
            "success": True,
            "user": user,
            "message": "Login successful!"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/auth/user/<user_id>', methods=['GET'])
def get_user(user_id):
    """Get user data by ID"""
    try:
        user = user_manager.get_user_by_id(user_id)
        
        if not user:
            return jsonify({"error": "User not found"}), 404
        
        return jsonify({"user": user})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/user/profile', methods=['POST'])
def update_user_profile():
    """Update user's body profile"""
    try:
        data = request.json
        user_id = data.get('user_id')
        
        if not user_id:
            return jsonify({"error": "User ID required"}), 400
        
        success = user_manager.update_profile(user_id, data)
        
        if success:
            return jsonify({"success": True, "message": "Profile updated"})
        else:
            return jsonify({"error": "User not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/user/select-plan', methods=['POST'])
def select_plan():
    """Record user's plan selection for RL"""
    try:
        data = request.json
        user_id = data.get('user_id')
        selected_plan = data.get('selected_plan')  # 'A', 'B', or 'C'
        all_plans = data.get('all_plans', {})
        
        if not user_id:
            return jsonify({"error": "User ID required"}), 400
        
        # Record the selection
        user_manager.record_plan_selection(user_id, selected_plan, all_plans)
        
        # Also update preference manager
        pm = PreferenceManager(user_id)
        if selected_plan in all_plans:
            plan = all_plans[selected_plan]
            pm.update_plan_features(plan, 1.0, variant_label=selected_plan)
            for meal in plan.get("meals", []):
                for item in meal.get("ingredients_detail", []):
                    pm.update_ingredient_score(item.get("name", ""), 0.2)
            pm.save_preferences()
        
        return jsonify({
            "success": True,
            "message": f"Plan {selected_plan} selected! This helps us learn your preferences."
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/user/stats/<user_id>', methods=['GET'])
def get_user_stats(user_id):
    """Get user's RL statistics"""
    try:
        stats = user_manager.get_user_stats(user_id)
        
        if not stats:
            return jsonify({"error": "User not found"}), 404
        
        return jsonify({"stats": stats})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)

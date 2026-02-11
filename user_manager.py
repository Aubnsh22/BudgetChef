import json
import os
import hashlib
import secrets
from datetime import datetime

USERS_FILE = 'users.json'

class UserManager:
    def __init__(self):
        self.users_file = USERS_FILE
        self.users = self._load_users()
    
    def _load_users(self):
        """Load users from JSON file"""
        if os.path.exists(self.users_file):
            try:
                with open(self.users_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_users(self):
        """Save users to JSON file"""
        with open(self.users_file, 'w') as f:
            json.dump(self.users, f, indent=2)
    
    def _hash_password(self, password, salt=None):
        """Hash password with salt"""
        if salt is None:
            salt = secrets.token_hex(16)
        hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return salt, hashed.hex()
    
    def register(self, email, password, name):
        """Register a new user"""
        email = email.lower().strip()
        
        if email in self.users:
            return None, "Email already registered"
        
        if len(password) < 6:
            return None, "Password must be at least 6 characters"
        
        if not email or '@' not in email:
            return None, "Invalid email address"
        
        salt, hashed_password = self._hash_password(password)
        user_id = f"user_{secrets.token_hex(8)}"
        
        self.users[email] = {
            "id": user_id,
            "email": email,
            "name": name or email.split('@')[0],
            "password_hash": hashed_password,
            "salt": salt,
            "created_at": datetime.now().isoformat(),
            "profile": None,  # Will store height, weight, etc.
            "preferences_history": [],  # RL feedback history
            "meal_plan_selections": [],  # Which plans they selected
            "total_plans_generated": 0
        }
        
        self._save_users()
        
        return self._get_safe_user(email), None
    
    def login(self, email, password):
        """Authenticate user"""
        email = email.lower().strip()
        
        if email not in self.users:
            return None, "Email not found"
        
        user = self.users[email]
        _, hashed = self._hash_password(password, user['salt'])
        
        if hashed != user['password_hash']:
            return None, "Incorrect password"
        
        # Update last login
        user['last_login'] = datetime.now().isoformat()
        self._save_users()
        
        return self._get_safe_user(email), None
    
    def _get_safe_user(self, email):
        """Return user data without sensitive fields"""
        user = self.users.get(email)
        if not user:
            return None
        
        return {
            "id": user['id'],
            "email": user['email'],
            "name": user['name'],
            "profile": user.get('profile'),
            "created_at": user['created_at'],
            "total_plans_generated": user.get('total_plans_generated', 0),
            "preferences_history": user.get('preferences_history', [])[-5:]  # Last 5 selections
        }
    
    def get_user_by_id(self, user_id):
        """Find user by ID"""
        for email, user in self.users.items():
            if user['id'] == user_id:
                return self._get_safe_user(email)
        return None
    
    def update_profile(self, user_id, profile_data):
        """Update user's body profile"""
        for email, user in self.users.items():
            if user['id'] == user_id:
                user['profile'] = {
                    'height': profile_data.get('height'),
                    'weight': profile_data.get('weight'),
                    'age': profile_data.get('age'),
                    'gender': profile_data.get('gender'),
                    'activity': profile_data.get('activity'),
                    'goal': profile_data.get('goal'),
                    'budget': profile_data.get('budget'),
                    'updated_at': datetime.now().isoformat()
                }
                self._save_users()
                return True
        return False
    
    def record_plan_selection(self, user_id, selected_plan, all_plans):
        """Record which plan variant user selected (for RL)"""
        for email, user in self.users.items():
            if user['id'] == user_id:
                selection = {
                    'timestamp': datetime.now().isoformat(),
                    'selected_variant': selected_plan,
                    'selected_calories': all_plans.get(selected_plan, {}).get('total_nutrition', {}).get('calories'),
                    'all_variants': list(all_plans.keys()),
                    'goal': user.get('profile', {}).get('goal', 'unknown')
                }
                
                if 'meal_plan_selections' not in user:
                    user['meal_plan_selections'] = []
                
                user['meal_plan_selections'].append(selection)
                user['total_plans_generated'] = user.get('total_plans_generated', 0) + 1
                
                self._save_users()
                return True
        return False
    
    def record_ingredient_feedback(self, user_id, liked_ingredients, disliked_ingredients):
        """Record ingredient preferences for RL"""
        for email, user in self.users.items():
            if user['id'] == user_id:
                feedback = {
                    'timestamp': datetime.now().isoformat(),
                    'liked': liked_ingredients,
                    'disliked': disliked_ingredients
                }
                
                if 'preferences_history' not in user:
                    user['preferences_history'] = []
                
                user['preferences_history'].append(feedback)
                self._save_users()
                return True
        return False
    
    def get_user_stats(self, user_id):
        """Get user's RL statistics"""
        for email, user in self.users.items():
            if user['id'] == user_id:
                selections = user.get('meal_plan_selections', [])
                
                # Analyze preferences
                variant_counts = {}
                for sel in selections:
                    v = sel.get('selected_variant', 'unknown')
                    variant_counts[v] = variant_counts.get(v, 0) + 1
                
                return {
                    'total_plans': len(selections),
                    'favorite_variant': max(variant_counts, key=variant_counts.get) if variant_counts else None,
                    'variant_distribution': variant_counts,
                    'recent_selections': selections[-10:]
                }
        return None

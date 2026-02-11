import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { FiArrowLeft, FiUser, FiActivity, FiTarget, FiDollarSign, FiHeart } from 'react-icons/fi';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './ProfileBuilder.css';

const ProfileBuilder = ({ onGenerate, isLoading, initialData }) => {
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [formData, setFormData] = useState(initialData || {
    user_id: user?.id || 'user_' + Math.random().toString(36).substr(2, 9),
    height: '',
    weight: '',
    age: '',
    gender: 'M',
    activity: 'moderate',
    goal: 'cut',
    budget: '',
    proteins: [],
    carbs: [],
    vegetables: [],
    fats: []
  });

  const [activeSection, setActiveSection] = useState(0);

  const activityLevels = [
    { value: 'sedentary', label: 'Sedentary', desc: 'Little to no exercise' },
    { value: 'light', label: 'Light', desc: '1-2 days/week' },
    { value: 'moderate', label: 'Moderate', desc: '3-5 days/week' },
    { value: 'active', label: 'Active', desc: '6-7 days/week' },
    { value: 'very_active', label: 'Very Active', desc: 'Intense daily' }
  ];

  const goals = [
    { value: 'cut', label: 'Cut', desc: 'Lose fat', icon: '🔥', color: '#e74c3c' },
    { value: 'maintain', label: 'Maintain', desc: 'Stay balanced', icon: '⚖️', color: '#3498db' },
    { value: 'bulk', label: 'Bulk', desc: 'Build muscle', icon: '💪', color: '#2ecc71' }
  ];

  const proteinOptions = ['Chicken Breast', 'Chicken Thighs', 'Salmon', 'Beef', 'Tofu', 'Eggs', 'Greek Yogurt', 'Cottage Cheese'];
  const carbOptions = ['Brown Rice', 'White Rice', 'Quinoa', 'Sweet Potatoes', 'Rolled Oats', 'Spaghetti'];
  const vegetableOptions = ['Broccoli', 'Spinach', 'Carrots', 'Zucchini', 'Green Beans', 'Asparagus'];
  const fatOptions = ['Olive Oil', 'Avocado', 'Mixed Nuts', 'Peanut Butter'];

  const handleChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  const togglePreference = (category, item) => {
    setFormData(prev => {
      const current = prev[category];
      const updated = current.includes(item) 
        ? current.filter(i => i !== item)
        : [...current, item];
      return { ...prev, [category]: updated };
    });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!formData.height || !formData.weight || !formData.age || !formData.budget) {
      alert('Please fill in all required fields');
      return;
    }
    onGenerate(formData);
  };

  const sections = [
    { title: 'Body Stats', icon: <FiUser /> },
    { title: 'Activity', icon: <FiActivity /> },
    { title: 'Goal', icon: <FiTarget /> },
    { title: 'Budget', icon: <FiDollarSign /> },
    { title: 'Preferences', icon: <FiHeart /> }
  ];

  return (
    <motion.div 
      className="profile-builder"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.4 }}
    >
      <header className="profile-header">
        <button className="btn-back" onClick={() => user ? navigate('/dashboard') : navigate('/')}>
          <FiArrowLeft />
          Back
        </button>
        <h1>Build Your Profile</h1>
        <p>Tell us about yourself for personalized meal plans</p>
      </header>

      <div className="profile-progress">
        {sections.map((section, index) => (
          <div 
            key={index}
            className={`progress-step ${index <= activeSection ? 'active' : ''}`}
            onClick={() => setActiveSection(index)}
          >
            <div className="step-icon">{section.icon}</div>
            <span>{section.title}</span>
          </div>
        ))}
      </div>

      <form className="profile-form" onSubmit={handleSubmit}>
        {/* Body Stats Section */}
        <motion.section 
          className={`form-section ${activeSection === 0 ? 'active' : ''}`}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
        >
          <h2>📊 Body Statistics</h2>
          <div className="input-grid">
            <div className="input-group">
              <label>Height (cm)</label>
              <input
                type="number"
                value={formData.height}
                onChange={(e) => handleChange('height', e.target.value)}
                placeholder="175"
                required
              />
            </div>
            <div className="input-group">
              <label>Weight (kg)</label>
              <input
                type="number"
                value={formData.weight}
                onChange={(e) => handleChange('weight', e.target.value)}
                placeholder="75"
                required
              />
            </div>
            <div className="input-group">
              <label>Age</label>
              <input
                type="number"
                value={formData.age}
                onChange={(e) => handleChange('age', e.target.value)}
                placeholder="28"
                required
              />
            </div>
            <div className="input-group">
              <label>Gender</label>
              <div className="gender-toggle">
                <button
                  type="button"
                  className={`gender-btn ${formData.gender === 'M' ? 'active' : ''}`}
                  onClick={() => handleChange('gender', 'M')}
                >
                  Male
                </button>
                <button
                  type="button"
                  className={`gender-btn ${formData.gender === 'F' ? 'active' : ''}`}
                  onClick={() => handleChange('gender', 'F')}
                >
                  Female
                </button>
              </div>
            </div>
          </div>
          <button type="button" className="btn-next" onClick={() => setActiveSection(1)}>
            Continue
          </button>
        </motion.section>

        {/* Activity Section */}
        <motion.section 
          className={`form-section ${activeSection === 1 ? 'active' : ''}`}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
        >
          <h2>🏃 Activity Level</h2>
          <div className="activity-grid">
            {activityLevels.map((level) => (
              <div
                key={level.value}
                className={`activity-card ${formData.activity === level.value ? 'selected' : ''}`}
                onClick={() => handleChange('activity', level.value)}
              >
                <span className="activity-label">{level.label}</span>
                <span className="activity-desc">{level.desc}</span>
              </div>
            ))}
          </div>
          <div className="section-nav">
            <button type="button" className="btn-prev" onClick={() => setActiveSection(0)}>Back</button>
            <button type="button" className="btn-next" onClick={() => setActiveSection(2)}>Continue</button>
          </div>
        </motion.section>

        {/* Goal Section */}
        <motion.section 
          className={`form-section ${activeSection === 2 ? 'active' : ''}`}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
        >
          <h2>🎯 Your Goal</h2>
          <div className="goals-grid">
            {goals.map((goal) => (
              <div
                key={goal.value}
                className={`goal-card ${formData.goal === goal.value ? 'selected' : ''}`}
                onClick={() => handleChange('goal', goal.value)}
                style={{ '--goal-color': goal.color }}
              >
                <span className="goal-icon">{goal.icon}</span>
                <span className="goal-label">{goal.label}</span>
                <span className="goal-desc">{goal.desc}</span>
              </div>
            ))}
          </div>
          <div className="section-nav">
            <button type="button" className="btn-prev" onClick={() => setActiveSection(1)}>Back</button>
            <button type="button" className="btn-next" onClick={() => setActiveSection(3)}>Continue</button>
          </div>
        </motion.section>

        {/* Budget Section */}
        <motion.section 
          className={`form-section ${activeSection === 3 ? 'active' : ''}`}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
        >
          <h2>💰 Daily Budget</h2>
          <div className="budget-input-wrapper">
            <span className="currency">$</span>
            <input
              type="number"
              className="budget-input"
              value={formData.budget}
              onChange={(e) => handleChange('budget', e.target.value)}
              placeholder="10"
              step="0.5"
              min="3"
              max="50"
              required
            />
            <span className="budget-label">per day</span>
          </div>
          <div className="budget-presets">
            {[5, 8, 10, 15, 20].map((amount) => (
              <button
                key={amount}
                type="button"
                className={`preset-btn ${formData.budget === String(amount) ? 'active' : ''}`}
                onClick={() => handleChange('budget', String(amount))}
              >
                ${amount}
              </button>
            ))}
          </div>
          <div className="section-nav">
            <button type="button" className="btn-prev" onClick={() => setActiveSection(2)}>Back</button>
            <button type="button" className="btn-next" onClick={() => setActiveSection(4)}>Continue</button>
          </div>
        </motion.section>

        {/* Preferences Section */}
        <motion.section 
          className={`form-section ${activeSection === 4 ? 'active' : ''}`}
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
        >
          <h2>🍴 Dietary Preferences</h2>
          <p className="preferences-hint">Select your favorite ingredients (optional)</p>
          
          <div className="preference-category">
            <h3>Proteins</h3>
            <div className="preference-chips">
              {proteinOptions.map((item) => (
                <button
                  key={item}
                  type="button"
                  className={`chip ${formData.proteins.includes(item) ? 'selected' : ''}`}
                  onClick={() => togglePreference('proteins', item)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div className="preference-category">
            <h3>Carbs</h3>
            <div className="preference-chips">
              {carbOptions.map((item) => (
                <button
                  key={item}
                  type="button"
                  className={`chip ${formData.carbs.includes(item) ? 'selected' : ''}`}
                  onClick={() => togglePreference('carbs', item)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div className="preference-category">
            <h3>Vegetables</h3>
            <div className="preference-chips">
              {vegetableOptions.map((item) => (
                <button
                  key={item}
                  type="button"
                  className={`chip ${formData.vegetables.includes(item) ? 'selected' : ''}`}
                  onClick={() => togglePreference('vegetables', item)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div className="preference-category">
            <h3>Healthy Fats</h3>
            <div className="preference-chips">
              {fatOptions.map((item) => (
                <button
                  key={item}
                  type="button"
                  className={`chip ${formData.fats.includes(item) ? 'selected' : ''}`}
                  onClick={() => togglePreference('fats', item)}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div className="section-nav">
            <button type="button" className="btn-prev" onClick={() => setActiveSection(3)}>Back</button>
            <motion.button 
              type="submit" 
              className="btn-primary btn-generate"
              disabled={isLoading}
              whileHover={{ scale: 1.02 }}
              whileTap={{ scale: 0.98 }}
            >
              {isLoading ? (
                <>
                  <div className="spinner"></div>
                  Generating...
                </>
              ) : (
                <>
                  Generate Meal Plans 🚀
                </>
              )}
            </motion.button>
          </div>
        </motion.section>
      </form>
    </motion.div>
  );
};

export default ProfileBuilder;

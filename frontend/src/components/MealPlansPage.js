import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { FiArrowLeft, FiCheck, FiChevronDown, FiChevronUp, FiAward } from 'react-icons/fi';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import MealCard3D from './MealCard3D';
import './MealPlansPage.css';

const MealPlansPage = ({ plans, userProfile }) => {
  const [selectedPlan, setSelectedPlan] = useState(null);
  const [expandedMeal, setExpandedMeal] = useState(null);
  const { user, recordPlanSelection } = useAuth();
  const navigate = useNavigate();

  const planKeys = ['A', 'B', 'C'];
  const planColors = {
    A: { primary: '#2ecc71', gradient: 'linear-gradient(135deg, #2ecc71 0%, #27ae60 100%)' },
    B: { primary: '#3498db', gradient: 'linear-gradient(135deg, #3498db 0%, #2980b9 100%)' },
    C: { primary: '#e74c3c', gradient: 'linear-gradient(135deg, #e74c3c 0%, #c0392b 100%)' }
  };

  const getMacroPercentage = (value, type) => {
    const targets = { calories: 2500, protein: 200, carbs: 300, fats: 100 };
    return Math.min(100, (value / targets[type]) * 100);
  };

  const handleSelectWinner = async (planKey) => {
    setSelectedPlan(planKey);
    
    // Send RL feedback if user is logged in
    if (user) {
      const selectedPlanData = plans?.plans?.[planKey];
      await recordPlanSelection(planKey, selectedPlanData, userProfile);
    }
  };

  const toggleMealExpand = (planKey, mealIndex) => {
    const key = `${planKey}-${mealIndex}`;
    setExpandedMeal(expandedMeal === key ? null : key);
  };

  return (
    <motion.div 
      className="meal-plans-page"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <header className="plans-header">
        <button className="btn-back" onClick={() => navigate('/profile-builder')}>
          <FiArrowLeft />
          Back to Profile
        </button>
        <div className="header-content">
          <h1>Your Meal Plans</h1>
          <p>Choose the plan that fits your lifestyle</p>
        </div>
        <div className="goal-badge">
          <span>{userProfile?.goal?.toUpperCase()}</span>
        </div>
      </header>

      {/* 3D Interactive Meal Cards */}
      <section className="meal-carousel">
        <h2 className="section-title">🍽️ Today's Meals Preview</h2>
        <div className="carousel-container">
          {plans?.plans?.A?.meals?.map((meal, index) => (
            <MealCard3D 
              key={index}
              meal={meal}
              index={index}
            />
          ))}
        </div>
      </section>

      {/* Plan Comparison */}
      <section className="plans-comparison">
        <h2 className="section-title">📊 Compare Plan Variants</h2>
        <div className="plans-grid">
          {planKeys.map((key) => {
            const plan = plans?.plans?.[key];
            if (!plan) return null;

            const isSelected = selectedPlan === key;
            const totalNutrition = plan.total_nutrition || {};
            const budgetUsage = ((plan.total_cost / userProfile?.budget) * 100).toFixed(0);

            return (
              <motion.div 
                key={key}
                className={`plan-card ${isSelected ? 'selected' : ''}`}
                style={{ '--plan-color': planColors[key].primary }}
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: planKeys.indexOf(key) * 0.1 }}
                whileHover={{ y: -8 }}
              >
                {isSelected && (
                  <div className="winner-badge">
                    <FiAward /> Winner
                  </div>
                )}
                
                <div className="plan-header" style={{ background: planColors[key].gradient }}>
                  <span className="plan-letter">PLAN {key}</span>
                  <h3 className="plan-variant">{plan.variant_label || plan.variant}</h3>
                </div>

                <div className="plan-stats">
                  <div className="stat-row">
                    <div className="stat-item">
                      <span className="stat-value">{Math.round(totalNutrition.calories || 0)}</span>
                      <span className="stat-label">Calories</span>
                      <div className="stat-bar">
                        <div 
                          className="stat-fill" 
                          style={{ width: `${getMacroPercentage(totalNutrition.calories, 'calories')}%` }}
                        ></div>
                      </div>
                    </div>
                    <div className="stat-item">
                      <span className="stat-value">{Math.round(totalNutrition.protein || 0)}g</span>
                      <span className="stat-label">Protein</span>
                      <div className="stat-bar protein">
                        <div 
                          className="stat-fill" 
                          style={{ width: `${getMacroPercentage(totalNutrition.protein, 'protein')}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>
                  <div className="stat-row">
                    <div className="stat-item">
                      <span className="stat-value">{Math.round(totalNutrition.carbs || 0)}g</span>
                      <span className="stat-label">Carbs</span>
                      <div className="stat-bar carbs">
                        <div 
                          className="stat-fill" 
                          style={{ width: `${getMacroPercentage(totalNutrition.carbs, 'carbs')}%` }}
                        ></div>
                      </div>
                    </div>
                    <div className="stat-item">
                      <span className="stat-value">{Math.round(totalNutrition.fats || 0)}g</span>
                      <span className="stat-label">Fats</span>
                      <div className="stat-bar fats">
                        <div 
                          className="stat-fill" 
                          style={{ width: `${getMacroPercentage(totalNutrition.fats, 'fats')}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="plan-cost">
                  <div className="cost-info">
                    <span className="cost-value">${plan.total_cost?.toFixed(2)}</span>
                    <span className="cost-label">/ day</span>
                  </div>
                  <div className="budget-usage">
                    <span className="usage-value">{budgetUsage}%</span>
                    <span className="usage-label">of budget</span>
                  </div>
                </div>

                {/* Expandable Meals */}
                <div className="plan-meals">
                  {plan.meals?.map((meal, mealIndex) => {
                    const isExpanded = expandedMeal === `${key}-${mealIndex}`;
                    return (
                      <div key={mealIndex} className="meal-item">
                        <button 
                          className="meal-header"
                          onClick={() => toggleMealExpand(key, mealIndex)}
                        >
                          <span className="meal-emoji">
                            {mealIndex === 0 ? '🌅' : mealIndex === 1 ? '☀️' : '🌙'}
                          </span>
                          <span className="meal-name">{meal.name}</span>
                          <span className="meal-cals">{Math.round(meal.nutrition?.calories || 0)} kcal</span>
                          {isExpanded ? <FiChevronUp /> : <FiChevronDown />}
                        </button>
                        
                        <AnimatePresence>
                          {isExpanded && (
                            <motion.div 
                              className="meal-details"
                              initial={{ height: 0, opacity: 0 }}
                              animate={{ height: 'auto', opacity: 1 }}
                              exit={{ height: 0, opacity: 0 }}
                              transition={{ duration: 0.3 }}
                            >
                              <div className="ingredients-list">
                                {meal.items?.map((item, i) => (
                                  <span key={i} className="ingredient-chip">{item}</span>
                                ))}
                              </div>
                              {meal.description && (
                                <p className="meal-description">{meal.description}</p>
                              )}
                              <div className="meal-macros">
                                <span>P: {Math.round(meal.nutrition?.protein || 0)}g</span>
                                <span>C: {Math.round(meal.nutrition?.carbs || 0)}g</span>
                                <span>F: {Math.round(meal.nutrition?.fats || 0)}g</span>
                              </div>
                            </motion.div>
                          )}
                        </AnimatePresence>
                      </div>
                    );
                  })}
                </div>

                <motion.button 
                  className={`btn-select ${isSelected ? 'selected' : ''}`}
                  onClick={() => handleSelectWinner(key)}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                >
                  {isSelected ? (
                    <>
                      <FiCheck /> Selected
                    </>
                  ) : (
                    'Select This Plan'
                  )}
                </motion.button>
              </motion.div>
            );
          })}
        </div>
      </section>
    </motion.div>
  );
};

export default MealPlansPage;

import React, { useState } from 'react';
import { motion } from 'framer-motion';
import './MealCard3D.css';

const MealCard3D = ({ meal, index }) => {
  const [isFlipped, setIsFlipped] = useState(false);
  const [rotation, setRotation] = useState({ x: 0, y: 0 });

  const mealEmojis = ['🌅', '☀️', '🌙'];
  const mealTimes = ['Breakfast', 'Lunch', 'Dinner'];
  const plateImages = ['🥣', '🍽️', '🥗'];

  const handleMouseMove = (e) => {
    const card = e.currentTarget;
    const rect = card.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const centerX = rect.width / 2;
    const centerY = rect.height / 2;
    
    const rotateX = (y - centerY) / 10;
    const rotateY = (centerX - x) / 10;
    
    setRotation({ x: rotateX, y: rotateY });
  };

  const handleMouseLeave = () => {
    setRotation({ x: 0, y: 0 });
  };

  const handleClick = () => {
    setIsFlipped(!isFlipped);
  };

  // Get ingredient icons based on category
  const getIngredientIcon = (item) => {
    const name = item.toLowerCase();
    if (name.includes('chicken') || name.includes('beef') || name.includes('salmon')) return '🍖';
    if (name.includes('egg')) return '🥚';
    if (name.includes('yogurt') || name.includes('cheese') || name.includes('cottage')) return '🥛';
    if (name.includes('rice') || name.includes('oat') || name.includes('quinoa')) return '🍚';
    if (name.includes('potato') || name.includes('sweet')) return '🥔';
    if (name.includes('broccoli') || name.includes('spinach') || name.includes('green')) return '🥦';
    if (name.includes('banana') || name.includes('fruit')) return '🍌';
    if (name.includes('avocado')) return '🥑';
    if (name.includes('oil') || name.includes('nut') || name.includes('butter')) return '🥜';
    return '🍴';
  };

  return (
    <motion.div 
      className="meal-card-3d"
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onClick={handleClick}
      style={{
        transform: `perspective(1000px) rotateX(${rotation.x}deg) rotateY(${rotation.y}deg)`,
      }}
      initial={{ opacity: 0, y: 50 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.15 }}
      whileHover={{ scale: 1.05 }}
    >
      <div className={`card-inner ${isFlipped ? 'flipped' : ''}`}>
        {/* Front of card - Plate view */}
        <div className="card-front">
          <div className="card-glow"></div>
          <div className="meal-time-badge">
            <span>{mealEmojis[index]}</span>
            <span>{mealTimes[index]}</span>
          </div>
          
          <div className="plate-container">
            <div className="plate">
              <div className="plate-inner">
                <span className="main-emoji">{plateImages[index]}</span>
              </div>
              <div className="plate-ring"></div>
            </div>
            
            {/* Floating ingredient icons */}
            <div className="floating-ingredients">
              {meal?.items?.slice(0, 4).map((item, i) => (
                <motion.div 
                  key={i}
                  className={`floating-ingredient ingredient-${i}`}
                  animate={{ 
                    y: [0, -8, 0],
                    rotate: [0, 5, -5, 0]
                  }}
                  transition={{ 
                    duration: 3,
                    delay: i * 0.3,
                    repeat: Infinity,
                    repeatType: 'loop'
                  }}
                >
                  {getIngredientIcon(item)}
                </motion.div>
              ))}
            </div>
          </div>
          
          <div className="meal-info">
            <h3>{meal?.name || mealTimes[index]}</h3>
            <div className="quick-stats">
              <span className="cal-badge">{Math.round(meal?.nutrition?.calories || 0)} kcal</span>
              <span className="protein-badge">{Math.round(meal?.nutrition?.protein || 0)}g protein</span>
            </div>
          </div>
          
          <p className="flip-hint">Click to see details</p>
        </div>
        
        {/* Back of card - Details view */}
        <div className="card-back">
          <div className="back-header">
            <span>{mealEmojis[index]}</span>
            <h3>{meal?.name || mealTimes[index]}</h3>
          </div>
          
          <div className="ingredients-grid">
            {meal?.items?.map((item, i) => (
              <div key={i} className="ingredient-item">
                <span className="ingredient-icon">{getIngredientIcon(item)}</span>
                <span className="ingredient-name">{item}</span>
              </div>
            ))}
          </div>
          
          <div className="macro-breakdown">
            <div className="macro">
              <div className="macro-circle protein">
                <span>{Math.round(meal?.nutrition?.protein || 0)}</span>
              </div>
              <span>Protein</span>
            </div>
            <div className="macro">
              <div className="macro-circle carbs">
                <span>{Math.round(meal?.nutrition?.carbs || 0)}</span>
              </div>
              <span>Carbs</span>
            </div>
            <div className="macro">
              <div className="macro-circle fats">
                <span>{Math.round(meal?.nutrition?.fats || 0)}</span>
              </div>
              <span>Fats</span>
            </div>
          </div>
          
          <p className="flip-hint">Click to flip back</p>
        </div>
      </div>
    </motion.div>
  );
};

export default MealCard3D;

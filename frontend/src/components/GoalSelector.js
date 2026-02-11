import React from 'react';
import './GoalSelector.css';

const GoalSelector = () => {
  const goals = [
    {
      id: 'bulk',
      title: 'Bulk',
      subtitle: 'Build Muscle Mass',
      description: 'Fuel your growth with high-protein meal plans designed to maximize muscle gains and strength development.',
      image: '/images/bulk.png',
      features: ['High protein meals', 'Calorie surplus', 'Strength focused']
    },
    {
      id: 'cut',
      title: 'Cut',
      subtitle: 'Lose Body Fat',
      description: 'Achieve a lean physique with smart calorie deficit meals that preserve muscle while burning fat.',
      image: '/images/cut.png',
      features: ['Low calorie', 'High volume', 'Muscle preservation']
    },
    {
      id: 'maintain',
      title: 'Maintain',
      subtitle: 'Stay Balanced',
      description: 'Sustain your current physique with balanced nutrition and flexible eating habits for long-term success.',
      image: '/images/maintain.png',
      features: ['Balanced macros', 'Sustainable habits', 'Consistent results']
    }
  ];

  return (
    <section className="goals-showcase-section">
      <div className="goals-showcase-container">
        
        <div className="showcase-header">
          <h2 className="showcase-title">Your Fitness Journey, Personalized</h2>
          <p className="showcase-subtitle">
            Our AI-powered algorithm crafts custom meal plans tailored to your specific fitness goals
          </p>
        </div>

        <div className="goals-grid">
          {goals.map((goal, index) => (
            <div key={goal.id} className="goal-showcase-card" style={{ animationDelay: `${index * 0.1}s` }}>
              <div className="goal-image-wrapper">
                <img src={goal.image} alt={goal.title} className="goal-image" />
                <div className="goal-image-overlay"></div>
              </div>
              
              <div className="goal-content">
                <div className="goal-badge">{goal.subtitle}</div>
                <h3 className="goal-title">{goal.title}</h3>
                <p className="goal-description">{goal.description}</p>
                
                <ul className="goal-features">
                  {goal.features.map((feature, idx) => (
                    <li key={idx}>
                      <svg className="check-icon" width="16" height="16" viewBox="0 0 16 16" fill="none">
                        <path d="M13.3333 4L6 11.3333L2.66667 8" stroke="#22c55e" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                      </svg>
                      {feature}
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>

        <div className="showcase-cta">
          <button className="showcase-button">
            Get Your Personalized Plan
            <svg className="arrow-icon" width="20" height="20" viewBox="0 0 20 20" fill="none">
              <path d="M7.5 5L12.5 10L7.5 15" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
          </button>
          <p className="showcase-note">AI-powered meal planning • Budget-friendly • Instant results</p>
        </div>

      </div>
    </section>
  );
};

export default GoalSelector;

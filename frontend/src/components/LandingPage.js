import React, { useEffect, useState } from 'react';
import { motion, useTransform, useScroll } from 'framer-motion';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import GoalSelector from './GoalSelector';
import './LandingPage.css';

const LandingPage = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mealRotation, setMealRotation] = useState(0);
  const [scrollPosition, setScrollPosition] = useState(0);
  const { scrollY } = useScroll();

  // Redirect logged-in users to dashboard
  useEffect(() => {
    if (user) {
      navigate('/dashboard');
    }
  }, [user, navigate]);

  // Handle scroll-based rotation and parallax
  useEffect(() => {
    const handleScroll = () => {
      const position = window.scrollY;
      // Rotate based on scroll position (1 degree per 5 pixels scrolled)
      const rotation = position / 5;
      setMealRotation(rotation);
      setScrollPosition(position);
    };

    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleStartPlanning = () => {
    if (user) {
      navigate('/dashboard');
    } else {
      navigate('/auth');
    }
  };

  return (
    <motion.div 
      className="landing-page"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.4 }}
    >
      {/* Floating Decorative Elements - Bold & Minimal */}
      <motion.img 
        src="/images/chicken.png"
        alt="Chicken"
        className="global-float tomato-big-1"
        style={{ 
          y: scrollPosition * 0.08, 
          rotate: scrollPosition * 0.02,
          filter: `blur(${Math.abs(scrollPosition * 0.001)}px)`
        }}
      />
      <motion.img 
        src="/images/leave.png"
        alt="Leaf"
        className="global-float leaf-big-1"
        style={{ 
          y: scrollPosition * -0.06, 
          rotate: scrollPosition * -0.025,
          filter: `blur(${Math.abs(scrollPosition * 0.0008)}px)`
        }}
      />
      <motion.img 
        src="/images/tomato.png"
        alt="Tomato"
        className="global-float tomato-big-2"
        style={{ 
          y: scrollPosition * 0.12, 
          rotate: scrollPosition * 0.035,
          filter: `blur(${Math.abs(scrollPosition * 0.0012)}px)`
        }}
      />

      {/* Navigation Header */}
      <header className="nav-header">
        <div className="nav-container">
          <div className="nav-logo">
            <span className="logo-text">Budget<span className="logo-accent">Chef</span></span>
          </div>
          
          <nav className="nav-menu">
            <a href="#home" className="nav-link active">Home</a>
            <a href="#how-it-works" className="nav-link">How It Works</a>
            <a href="#features" className="nav-link">Features</a>
            <a href="#about" className="nav-link">About</a>
          </nav>

          <div className="nav-actions">
            <button className="btn-signup" onClick={handleStartPlanning}>
              Get Started
            </button>
          </div>
        </div>
      </header>

      {/* User Status Header */}
      {user && (
        <div className="user-header">
          <div className="user-info">
            <span>Welcome, {user.name}</span>
          </div>
          <button className="btn-logout" onClick={logout}>
            Logout
          </button>
        </div>
      )}
      
      {/* Hero Section */}
      <section className="hero">
        <div className="hero-content">
          <motion.h1 
            className="hero-title"
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.2 }}
          >
            Smart Meal<br />
            Planning on<br />
            Any Budget.
          </motion.h1>
          
          <motion.div 
            className="hero-buttons"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.4 }}
          >
            <button className="btn-primary-red" onClick={handleStartPlanning}>
              Create My Plan
            </button>
            <button className="btn-secondary-white" onClick={handleStartPlanning}>
              See How It Works
            </button>
          </motion.div>

          <motion.div 
            className="reviews-section"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.6 }}
          >
            <span className="reviews-label">Reviews</span>
            <div className="user-avatars">
              <div className="avatar avatar-1"></div>
              <div className="avatar avatar-2"></div>
              <div className="avatar avatar-3"></div>
              <div className="avatar avatar-4"></div>
              <div className="avatar-more">20+</div>
            </div>
            <div className="star-rating">
              <span className="star">★</span>
              <span className="star">★</span>
              <span className="star">★</span>
              <span className="star">★</span>
              <span className="star">★</span>
            </div>
          </motion.div>
        </div>

        <motion.div 
          className="hero-image"
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.8, delay: 0.3 }}
        >
          <div className="food-container">
            <motion.img 
              src="/images/meal.png" 
              alt="Delicious Salad" 
              className="main-meal-image"
              style={{ rotate: mealRotation }}
              transition={{ type: "spring", stiffness: 50, damping: 20 }}
            />
          </div>
        </motion.div>
      </section>

      {/* Fitness Goals Section - GTA V Style */}
      <GoalSelector />

      {/* Program Explanation Section */}
      <section className="program-section" id="how-it-works">
        <div className="container">
          <motion.div 
            className="section-header"
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <h2 className="section-title">How BudgetChef Works</h2>
            <p className="section-subtitle">Transform your meal planning with AI-powered precision</p>
          </motion.div>
          
          <div className="feature-cards">
            <motion.div 
              className="feature-card"
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.1 }}
            >
              <div className="feature-image">
                <img src="/images/meal.png" alt="Smart Planning" />
              </div>
              <h3>Smart Planning</h3>
              <p>AI analyzes your preferences, budget, and nutritional needs to create perfect meal plans</p>
              <div className="feature-price">Free to Start</div>
              <button className="feature-btn">
              </button>
            </motion.div>
            
            <motion.div 
              className="feature-card"
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.2 }}
            >
              <div className="feature-image">
                <img src="/images/meal.png" alt="Budget Optimization" />
              </div>
              <h3>Budget Optimization</h3>
              <p>Maximize nutrition while minimizing costs with intelligent ingredient selection</p>
              <div className="feature-price">Save 50%</div>
              <button className="feature-btn">
              </button>
            </motion.div>
            
            <motion.div 
              className="feature-card"
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.3 }}
            >
              <div className="feature-image">
                <img src="/images/meal.png" alt="Personal Learning" />
              </div>
              <h3>Personal Learning</h3>
              <p>Our system learns from your choices to continuously improve recommendations</p>
              <div className="feature-price">Get Smarter</div>
              <button className="feature-btn">
              </button>
            </motion.div>
          </div>
        </div>
      </section>

      {/* About Section */}
      <section className="about" id="about">
        <div className="container">
          <div className="about-content-simple">
            <motion.div 
              className="about-text-centered"
              initial={{ opacity: 0, y: 30 }}
              whileInView={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
            >
              <h2>About BudgetChef</h2>
              <p>
                We believe that everyone deserves access to healthy, delicious meals 
                regardless of their budget. Our AI-powered platform creates personalized 
                meal plans that maximize nutrition while minimizing costs.
              </p>
              <p>
                With BudgetChef, you'll discover new recipes, reduce food waste, 
                and enjoy restaurant-quality meals at home.
              </p>
              <button className="btn-primary-red" onClick={handleStartPlanning}>
                Get Started Today
              </button>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="footer">
        <div className="container">
          <div className="footer-content">
            <div className="footer-section">
              <h3>Budget<span className="logo-accent">Chef</span></h3>
              <p>Making healthy eating affordable for everyone.</p>
              <div className="social-links">
                <span className="social-link">📱</span>
                <span className="social-link">📧</span>
                <span className="social-link">🌐</span>
              </div>
            </div>
            <div className="footer-section">
              <h4>Quick Links</h4>
              <ul>
                <li><a href="#home">Home</a></li>
                <li><a href="#how-it-works">How It Works</a></li>
                <li><a href="#features">Features</a></li>
                <li><a href="#about">About</a></li>
              </ul>
            </div>
            <div className="footer-section">
              <h4>Features</h4>
              <ul>
                <li>Meal Planning</li>
                <li>Budget Tracking</li>
                <li>Recipe Library</li>
                <li>Nutrition Analysis</li>
              </ul>
            </div>
            <div className="footer-section">
              <h4>Support</h4>
              <ul>
                <li>Help Center</li>
                <li>Contact Us</li>
                <li>Privacy Policy</li>
                <li>Terms of Service</li>
              </ul>
            </div>
          </div>
          <div className="footer-bottom">
            <p>&copy; 2026 BudgetChef. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </motion.div>
  );
};

export default LandingPage;
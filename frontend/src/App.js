import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, useNavigate } from 'react-router-dom';
import { AnimatePresence } from 'framer-motion';
import { AuthProvider, useAuth } from './context/AuthContext';
import LandingPage from './components/LandingPage';
import AuthPage from './components/AuthPage';
import UserDashboard from './components/UserDashboard';
import ProfileBuilder from './components/ProfileBuilder';
import MealPlansPage from './components/MealPlansPage';
import './styles/App.css';

function AppContent() {
  const { user, isGuest, loading } = useAuth();
  const [userProfile, setUserProfile] = useState(null);
  const [mealPlans, setMealPlans] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const navigate = useNavigate();

  const handleGeneratePlans = async (profileData) => {
    setIsLoading(true);
    setUserProfile(profileData);
    
    try {
      const response = await fetch('/generate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(profileData),
      });
      
      const data = await response.json();
      setMealPlans(data);
      navigate('/meal-plans');
    } catch (error) {
      console.error('Error generating plans:', error);
      alert('Failed to generate meal plans. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="app">
      <AnimatePresence mode="wait">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/dashboard" element={user ? <UserDashboard /> : <LandingPage />} />
          <Route path="/profile-builder" element={
            <ProfileBuilder 
              onGenerate={handleGeneratePlans}
              isLoading={isLoading}
              initialData={userProfile}
            />
          } />
          <Route path="/meal-plans" element={
            mealPlans ? (
              <MealPlansPage 
                plans={mealPlans}
                userProfile={userProfile}
              />
            ) : (
              <ProfileBuilder 
                onGenerate={handleGeneratePlans}
                isLoading={isLoading}
                initialData={userProfile}
              />
            )
          } />
        </Routes>
      </AnimatePresence>
    </div>
  );
}

function App() {
  return (
    <Router>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </Router>
  );
}

export default App;

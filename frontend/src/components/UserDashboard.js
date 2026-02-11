import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { FiUser, FiActivity, FiTrendingUp, FiSettings, FiLogOut, FiTool, FiTarget } from 'react-icons/fi';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import './UserDashboard.css';

const UserDashboard = () => {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const navigate = useNavigate();

  const menuItems = [
    { id: 'overview', icon: <FiActivity />, label: 'Overview' },
    { id: 'profile', icon: <FiUser />, label: 'Profile' },
    { id: 'history', icon: <FiTrendingUp />, label: 'History' },
    { id: 'settings', icon: <FiSettings />, label: 'Settings' }
  ];

  const stats = [
    { label: 'Plans Generated', value: '12', icon: <FiTool /> },
    { label: 'Goals Achieved', value: '8', icon: <FiTarget /> },
    { label: 'Money Saved', value: '$124', icon: <FiTrendingUp /> }
  ];

  const renderTabContent = () => {
    switch (activeTab) {
      case 'overview':
        return (
          <div className="overview-content">
            <div className="welcome-section">
              <h2>Welcome back, {user?.name}!</h2>
              <p>Ready to plan some delicious, budget-friendly meals?</p>
              <motion.button 
                className="btn-primary generate-btn"
                onClick={() => navigate('/profile-builder')}
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <FiTool />
                Generate New Meal Plan
              </motion.button>
            </div>

            <div className="stats-grid">
              {stats.map((stat, index) => (
                <motion.div 
                  key={stat.label}
                  className="stat-card"
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: index * 0.1 }}
                >
                  <div className="stat-icon">{stat.icon}</div>
                  <div className="stat-info">
                    <span className="stat-value">{stat.value}</span>
                    <span className="stat-label">{stat.label}</span>
                  </div>
                </motion.div>
              ))}
            </div>

            <div className="recent-activity">
              <h3>Recent Activity</h3>
              <div className="activity-list">
                <div className="activity-item">
                  <div className="activity-icon">🍝</div>
                  <div className="activity-details">
                    <span className="activity-title">Generated Mediterranean Plan</span>
                    <span className="activity-time">2 hours ago</span>
                  </div>
                </div>
                <div className="activity-item">
                  <div className="activity-icon">💰</div>
                  <div className="activity-details">
                    <span className="activity-title">Saved $15 on groceries</span>
                    <span className="activity-time">1 day ago</span>
                  </div>
                </div>
                <div className="activity-item">
                  <div className="activity-icon">🎯</div>
                  <div className="activity-details">
                    <span className="activity-title">Reached protein target</span>
                    <span className="activity-time">3 days ago</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        );
      
      case 'profile':
        return (
          <div className="profile-content">
            <h2>Profile Information</h2>
            <div className="profile-card">
              <div className="profile-header">
                <div className="profile-avatar">
                  <FiUser />
                </div>
                <div className="profile-info">
                  <h3>{user?.name}</h3>
                  <p>{user?.email}</p>
                </div>
              </div>
              <div className="profile-details">
                <div className="detail-item">
                  <label>Goal</label>
                  <span>{user?.profile?.goal || 'Not set'}</span>
                </div>
                <div className="detail-item">
                  <label>Budget</label>
                  <span>${user?.profile?.budget || 'Not set'}</span>
                </div>
                <div className="detail-item">
                  <label>Activity Level</label>
                  <span>{user?.profile?.activity || 'Not set'}</span>
                </div>
              </div>
            </div>
          </div>
        );
      
      case 'history':
        return (
          <div className="history-content">
            <h2>Meal Plan History</h2>
            <div className="history-list">
              <div className="history-item">
                <div className="history-date">Feb 1, 2026</div>
                <div className="history-plan">Mediterranean Bulking Plan</div>
                <div className="history-cost">$42.50</div>
              </div>
              <div className="history-item">
                <div className="history-date">Jan 28, 2026</div>
                <div className="history-plan">High-Protein Cutting Plan</div>
                <div className="history-cost">$38.75</div>
              </div>
              <div className="history-item">
                <div className="history-date">Jan 25, 2026</div>
                <div className="history-plan">Balanced Maintenance Plan</div>
                <div className="history-cost">$45.20</div>
              </div>
            </div>
          </div>
        );
      
      case 'settings':
        return (
          <div className="settings-content">
            <h2>Settings</h2>
            <div className="settings-section">
              <h3>Preferences</h3>
              <div className="setting-item">
                <label>Email Notifications</label>
                <input type="checkbox" defaultChecked />
              </div>
              <div className="setting-item">
                <label>Dark Mode</label>
                <input type="checkbox" />
              </div>
              <div className="setting-item">
                <label>Auto-generate Plans</label>
                <input type="checkbox" />
              </div>
            </div>
            <div className="settings-section">
              <h3>Account</h3>
              <button className="btn-secondary">Change Password</button>
              <button className="btn-danger" onClick={logout}>
                <FiLogOut />
                Logout
              </button>
            </div>
          </div>
        );
      
      default:
        return null;
    }
  };

  return (
    <motion.div 
      className="user-dashboard"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <aside className="dashboard-sidebar">
        <div className="sidebar-header">
          <div className="app-logo">
            <span className="logo-emoji">🍽️</span>
            <span className="logo-text">BudgetChef</span>
          </div>
        </div>
        
        <nav className="dashboard-nav">
          {menuItems.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${activeTab === item.id ? 'active' : ''}`}
              onClick={() => setActiveTab(item.id)}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-info">
            <div className="user-avatar">
              {user?.name?.charAt(0).toUpperCase()}
            </div>
            <div className="user-details">
              <span className="user-name">{user?.name}</span>
              <span className="user-email">{user?.email}</span>
            </div>
          </div>
        </div>
      </aside>

      <main className="dashboard-main">
        <div className="dashboard-content">
          {renderTabContent()}
        </div>
      </main>
    </motion.div>
  );
};

export default UserDashboard;
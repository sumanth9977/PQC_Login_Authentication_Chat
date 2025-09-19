import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useNavigate, useLocation } from 'react-router-dom';
import ThreeByThreeKEMDemo from './components/ThreeByThreeKEMDemo';
import SignIn from './components/SignIn';
import TestKeyOption from './components/TestKeyOption';
import Chat from './components/Chat';
import Home from './components/Home';
import './App.css';

const TabButton = ({ selected, onClick, children, disabled = false }) => (
  <button
    onClick={onClick}
    disabled={disabled}
    className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors duration-200 ${
      selected
        ? 'bg-blue-600 text-white shadow-md'
        : disabled
        ? 'text-gray-400 cursor-not-allowed'
        : 'text-gray-600 hover:bg-gray-100'
    }`}
  >
    {children}
  </button>
);

// Home Component for Authenticated Users
const HomeComponent = () => {
  const navigate = useNavigate();
  const [currentUser, setCurrentUser] = useState(null);

  useEffect(() => {
    const storedUser = localStorage.getItem('ml_kem_user');
    const storedToken = localStorage.getItem('ml_kem_token');
    
    if (!storedUser || !storedToken) {
      navigate('/signin');
      return;
    }
    
    setCurrentUser(storedUser);
  }, [navigate]);

  const handleSignOut = () => {
    localStorage.removeItem('ml_kem_token');
    localStorage.removeItem('ml_kem_user');
    localStorage.removeItem('ml_kem_shared_secret');
    navigate('/signin');
  };

  if (!currentUser) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <div className="mb-8 text-center">
          <h1 className="text-4xl font-bold text-gray-900 mb-2">
            ML-KEM Dashboard
          </h1>
          <p className="text-lg text-gray-600 mb-4">
            Welcome back, <span className="font-semibold text-blue-600">{currentUser}</span>!
          </p>
          <p className="text-sm text-blue-600">
            Post-Quantum Cryptography Learning Platform
          </p>
        </div>

        {/* User Info */}
        <div className="bg-white rounded-xl shadow-sm border p-6 mb-8">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <div className="w-16 h-16 bg-gradient-to-r from-blue-600 to-purple-600 rounded-full flex items-center justify-center">
                <span className="text-white text-2xl font-bold">
                  {currentUser.charAt(0).toUpperCase()}
                </span>
              </div>
              <div>
                <h2 className="text-xl font-semibold text-gray-900 toUpperCase">{currentUser}</h2>
                <p className="text-gray-600">Authenticated with ML-KEM-768</p>
                <div className="flex items-center mt-1">
                  <span className="w-2 h-2 bg-green-500 rounded-full mr-2"></span>
                  <span className="text-sm text-green-600">Post-Quantum Secured</span>
                </div>
              </div>
            </div>
            <button
              onClick={handleSignOut}
              className="bg-gray-500 hover:bg-gray-600 text-white px-4 py-2 rounded-lg transition-colors"
            >
              Sign Out
            </button>
          </div>
        </div>

        {/* Navigation Options */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-2 gap-6">
          
          {/* 3x3 KEM Demo */}
          <div 
            onClick={() => navigate('/demo')}
            className="bg-white rounded-xl shadow-sm border p-6 hover:shadow-md transition-shadow cursor-pointer group"
          >
            <div className="flex items-center space-x-4 mb-4">
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center group-hover:bg-blue-200 transition-colors">
                <span className="text-2xl">🔬</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900">3x3 KEM Demo</h3>
                <p className="text-sm text-gray-600">Educational Implementation</p>
              </div>
            </div>
            <p className="text-gray-600 text-sm">
              Interactive demonstration of ML-KEM concepts using simplified 3x3 matrices. 
              Perfect for learning the fundamentals.
            </p>
            <div className="mt-4 text-blue-600 text-sm font-medium group-hover:text-blue-700">
              Explore Demo →
            </div>
          </div>

          {/* Secure Chat */}
          <div 
            onClick={() => navigate('/chat')}
            className="bg-white rounded-xl shadow-sm border p-6 hover:shadow-md transition-shadow cursor-pointer group"
          >
            <div className="flex items-center space-x-4 mb-4">
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center group-hover:bg-green-200 transition-colors">
                <span className="text-2xl">💬</span>
              </div>
              <div>
                <h3 className="text-lg font-semibold text-gray-900">Secure Chat</h3>
                <p className="text-sm text-gray-600">End-to-End Encrypted</p>
              </div>
            </div>
            <p className="text-gray-600 text-sm">
              Real-time messaging with ML-KEM-768 key exchange and AES-256-GCM encryption. 
              Experience post-quantum security.
            </p>
            <div className="mt-4 text-green-600 text-sm font-medium group-hover:text-green-700">
              Start Chatting →
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="mt-12 text-center text-sm text-gray-500 space-y-2">
          <p>
            Educational ML-KEM Implementation - FIPS 203 Learning Tool
          </p>
          <p>
            This platform demonstrates post-quantum cryptography concepts and implementations.
          </p>
          <div className="flex justify-center space-x-4 mt-4">
            <span className="inline-flex items-center gap-1 text-xs">
              <span className="w-2 h-2 bg-blue-600 rounded-full"></span>
              ML-KEM-768
            </span>
            <span className="inline-flex items-center gap-1 text-xs">
              <span className="w-2 h-2 bg-purple-600 rounded-full"></span>
              AES-256-GCM
            </span>
            <span className="inline-flex items-center gap-1 text-xs">
              <span className="w-2 h-2 bg-green-600 rounded-full"></span>
              Post-Quantum Ready
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};

// Authentication Guard Component
const ProtectedRoute = ({ children }) => {
  const token = localStorage.getItem('ml_kem_token');
  const user = localStorage.getItem('ml_kem_user');
  
  if (!token || !user) {
    return <Navigate to="/signin" replace />;
  }
  
  return children;
};

// Public Route Component (redirects if already authenticated)
const PublicRoute = ({ children }) => {
  const token = localStorage.getItem('ml_kem_token');
  const user = localStorage.getItem('ml_kem_user');
  
  if (token && user) {
    return <Navigate to="/home" replace />;
  }
  
  return children;
};

// Main App Component with Routing
const App = () => {
  const [isOnline, setIsOnline] = useState(navigator.onLine);

  // Monitor online/offline status
  useEffect(() => {
    const handleOnline = () => setIsOnline(true);
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  // Test backend connectivity
  const [backendStatus, setBackendStatus] = useState('checking');

  useEffect(() => {
    const checkBackend = async () => {
      // FIXED: Use correct port 5001 to match ml-kem-signin.py
      const getApiUrl = () => {
        if (process.env.NODE_ENV === 'production') {
          return 'http://3.233.82.183:5001';  // Changed from 5000 to 5001
        } else {
          return 'http://localhost:5001';     // Changed from 5000 to 5001
        }
      };

      try {
        const response = await fetch(`${getApiUrl()}/`, {
          method: 'GET',
          headers: {
            'Content-Type': 'application/json',
          },
        });

        if (response.ok) {
          const result = await response.json();
          setBackendStatus(result.status === 'healthy' ? 'connected' : 'error');
          console.log('✅ Backend connected successfully:', result.service);
        } else {
          setBackendStatus('error');
          console.error('❌ Backend returned error status:', response.status);
        }
      } catch (error) {
        console.error('❌ Backend connectivity test failed:', error);
        setBackendStatus('error');
      }
    };

    if (isOnline) {
      checkBackend();
    } else {
      setBackendStatus('offline');
    }
  }, [isOnline]);

  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        {/* Global Status Bar */}
        {backendStatus !== 'connected' && (
          <div className={`p-3 text-center text-sm font-medium ${
            backendStatus === 'checking'
              ? 'bg-yellow-100 text-yellow-800'
              : backendStatus === 'offline'
              ? 'bg-gray-100 text-gray-800'
              : 'bg-red-100 text-red-800'
          }`}>
            {backendStatus === 'checking' && 'Checking ML-KEM backend connection...'}
            {backendStatus === 'offline' && 'You are offline'}
            {backendStatus === 'error' && 'ML-KEM Backend connection failed - Please ensure ml-kem-signin.py is running on port 5001'}
          </div>
        )}

        <Routes>
          {/* Public Routes */}
          <Route 
            path="/signin" 
            element={
              <PublicRoute>
                <SignIn />
              </PublicRoute>
            } 
          />
          
          {/* Protected Routes */}
          <Route 
            path="/home" 
            element={
              <ProtectedRoute>
                <HomeComponent />
              </ProtectedRoute>
            } 
          />
          
          <Route 
            path="/demo" 
            element={
              <ProtectedRoute>
                <div className="min-h-screen bg-gray-50">
                  <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                    <div className="mb-6">
                      <button
                        onClick={() => window.history.back()}
                        className="bg-gray-500 hover:bg-gray-600 text-white px-4 py-2 rounded-lg transition-colors"
                      >
                        ← Back to Home
                      </button>
                    </div>
                    <div className="bg-white rounded-xl shadow-sm">
                      <ThreeByThreeKEMDemo />
                    </div>
                  </div>
                </div>
              </ProtectedRoute>
            } 
          />
          
          <Route 
            path="/test-keys" 
            element={
              <ProtectedRoute>
                <TestKeyOption />
              </ProtectedRoute>
            } 
          />
          
          <Route 
            path="/chat" 
            element={
              <ProtectedRoute>
                <Chat />
              </ProtectedRoute>
            } 
          />
          
          {/* Default Route */}
          <Route path="/" element={<Navigate to="/signin" replace />} />
          
          {/* 404 Route */}
          <Route 
            path="*" 
            element={
              <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                <div className="text-center">
                  <h1 className="text-4xl font-bold text-gray-900 mb-2">404</h1>
                  <p className="text-gray-600 mb-4">Page not found</p>
                  <button
                    onClick={() => window.location.href = '/'}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg transition-colors"
                  >
                    Go Home
                  </button>
                </div>
              </div>
            } 
          />
        </Routes>
      </div>
    </Router>
  );
};

export default App;
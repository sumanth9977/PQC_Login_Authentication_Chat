import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

// Loading Component
const LoadingSpinner = () => (
  <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50 flex items-center justify-center">
    <div className="text-center">
      <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-blue-600 mx-auto mb-6"></div>
      <p className="text-gray-600 text-lg">Initializing quantum security...</p>
    </div>
  </div>
);

// Main Home Component
const Home = () => {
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
    return <LoadingSpinner />;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-50 to-blue-50">
      {/* Header Section */}
      <div className="text-center pt-12 pb-8">
        <h1 className="text-5xl font-bold text-gray-900 mb-4">
          ML-KEM Dashboard
        </h1>
        <p className="text-xl text-gray-600 mb-2">
          Welcome back, <span className="font-semibold text-blue-600">{currentUser}</span>
        </p>
        <p className="text-blue-600 font-medium">
          Post-Quantum Cryptography Learning Platform
        </p>
      </div>

      {/* Main Content Container */}
      <div className="flex flex-col items-center px-4 pb-12">
        
        {/* User Profile Card */}
        <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8 mb-8 w-full max-w-md">
          <div className="text-center">
            {/* Avatar */}
            <div className="relative mb-6">
              <div className="w-24 h-24 bg-gradient-to-br from-blue-600 via-purple-600 to-blue-800 rounded-full flex items-center justify-center mx-auto shadow-lg">
                <span className="text-white text-3xl font-bold">
                  {currentUser.charAt(0).toUpperCase()}
                </span>
              </div>
              <div className="absolute -bottom-2 -right-2 w-8 h-8 bg-green-500 rounded-full border-4 border-white flex items-center justify-center">
                <div className="w-3 h-3 bg-white rounded-full"></div>
              </div>
            </div>
            
            {/* User Info */}
            <h2 className="text-2xl font-bold text-gray-900 mb-2">{currentUser}</h2>
            <p className="text-gray-600 mb-3">Authenticated with ML-KEM-768</p>
            
            {/* Security Status */}
            <div className="inline-flex items-center bg-green-50 text-green-700 px-4 py-2 rounded-full text-sm font-medium mb-6">
              <div className="w-2 h-2 bg-green-500 rounded-full mr-2 animate-pulse"></div>
              Post-Quantum Secured
            </div>
            
            {/* Sign Out Button */}
            <button
              onClick={handleSignOut}
              className="w-full bg-gray-600 hover:bg-gray-700 text-white font-semibold py-3 px-6 rounded-xl transition-all duration-200 transform hover:scale-105"
            >
              Sign Out
            </button>
          </div>
        </div>

        {/* Navigation Cards */}
        <div className="w-full max-w-4xl">
          <div className="flex flex-col lg:flex-row gap-6 justify-center">
            
            {/* 3x3 KEM Demo Card */}
            <div 
              onClick={() => navigate('/demo')}
              className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8 cursor-pointer transform transition-all duration-300 hover:scale-105 hover:shadow-xl group flex-1 max-w-md"
            >
              <div className="text-center">
                <div className="w-16 h-16 bg-blue-100 rounded-2xl flex items-center justify-center mx-auto mb-6 group-hover:bg-blue-200 transition-colors">
                  <span className="text-3xl">🔬</span>
                </div>
                <h3 className="text-2xl font-bold text-gray-900 mb-2">3x3 KEM Demo</h3>
                <p className="text-blue-600 font-medium mb-4">Educational Implementation</p>
                <p className="text-gray-600 leading-relaxed mb-6">
                  Interactive demonstration of ML-KEM concepts using simplified 3x3 matrices. 
                  Perfect for learning the fundamentals of post-quantum cryptography.
                </p>
                <div className="inline-flex items-center text-blue-600 font-semibold group-hover:text-blue-700">
                  Explore Demo 
                  <svg className="w-5 h-5 ml-2 transform group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
                  </svg>
                </div>
              </div>
            </div>

            {/* Secure Chat Card */}
            <div 
              onClick={() => navigate('/chat')}
              className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8 cursor-pointer transform transition-all duration-300 hover:scale-105 hover:shadow-xl group flex-1 max-w-md"
            >
              <div className="text-center">
                <div className="w-16 h-16 bg-green-100 rounded-2xl flex items-center justify-center mx-auto mb-6 group-hover:bg-green-200 transition-colors">
                  <span className="text-3xl">💬</span>
                </div>
                <h3 className="text-2xl font-bold text-gray-900 mb-2">Secure Chat</h3>
                <p className="text-green-600 font-medium mb-4">End-to-End Encrypted</p>
                <p className="text-gray-600 leading-relaxed mb-6">
                  Real-time messaging with ML-KEM-768 key exchange and AES-256-GCM encryption. 
                  Experience the future of quantum-safe communication.
                </p>
                <div className="inline-flex items-center text-green-600 font-semibold group-hover:text-green-700">
                  Start Chatting 
                  <svg className="w-5 h-5 ml-2 transform group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" />
                  </svg>
                </div>
              </div>
            </div>

          </div>
        </div>

        {/* Footer */}
        <div className="mt-16 text-center max-w-2xl">
          <div className="bg-white/60 backdrop-blur-sm rounded-2xl p-6 border border-gray-200">
            <h4 className="font-bold text-gray-900 mb-2">Educational ML-KEM Implementation</h4>
            <p className="text-gray-600 mb-4">
              FIPS 203 Learning Tool - This platform demonstrates post-quantum cryptography concepts and implementations.
            </p>
            <div className="flex justify-center space-x-6 text-sm">
              <div className="flex items-center">
                <div className="w-3 h-3 bg-blue-600 rounded-full mr-2"></div>
                <span className="text-gray-700 font-medium">ML-KEM-768</span>
              </div>
              <div className="flex items-center">
                <div className="w-3 h-3 bg-purple-600 rounded-full mr-2"></div>
                <span className="text-gray-700 font-medium">AES-256-GCM</span>
              </div>
              <div className="flex items-center">
                <div className="w-3 h-3 bg-green-600 rounded-full mr-2"></div>
                <span className="text-gray-700 font-medium">Post-Quantum Ready</span>
              </div>
            </div>
          </div>
        </div>

      </div>
    </div>
  );
};

export default Home;
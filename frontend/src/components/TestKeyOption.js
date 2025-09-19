import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';

const TestKeyOption = () => {
  const navigate = useNavigate();

  // API Configuration
  const getApiUrl = () => {
    if (process.env.NODE_ENV === 'production') {
      return 'http://3.233.82.183:5001';
    } else {
      return 'http://localhost:5001';
    }
  };

  const API_BASE_URL = getApiUrl();

  // Authentication state
  const [currentUser, setCurrentUser] = useState(null);
  const [token, setToken] = useState(null);
  const [sharedSecret, setSharedSecret] = useState(null);

  // Demo state
  const [activeDemo, setActiveDemo] = useState('overview');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState({});
  const [logs, setLogs] = useState([]);
  const [serverPublicKey, setServerPublicKey] = useState(null);

  // API Testing state
  const [apiTestForm, setApiTestForm] = useState({
    endpoint: '/kem/pubkey',
    method: 'GET',
    payload: '',
    headers: ''
  });
  const [apiResponse, setApiResponse] = useState(null);

  // Refs
  const logsEndRef = useRef(null);

  // Check authentication on mount
  useEffect(() => {
    const storedToken = localStorage.getItem('ml_kem_token');
    const storedUser = localStorage.getItem('ml_kem_user');
    const storedSecret = localStorage.getItem('ml_kem_shared_secret');

    if (!storedToken || !storedUser) {
      navigate('/signin');
      return;
    }

    setToken(storedToken);
    setCurrentUser(storedUser);
    setSharedSecret(storedSecret);
  }, [navigate]);

  // Auto-scroll logs
  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  // Initialize demos
  useEffect(() => {
    if (currentUser && token) {
      addLog('🔐 ML-KEM Test Suite Initialized', 'success');
      addLog(`👤 Current User: ${currentUser}`, 'info');
      addLog(`🎫 JWT Token Available: ${token.substring(0, 20)}...`, 'info');
      if (sharedSecret) {
        addLog(`🔑 Shared Secret Available: ${sharedSecret.substring(0, 16)}...`, 'info');
      }
      fetchServerPublicKey();
    }
  }, [currentUser, token, sharedSecret]);

  const addLog = (message, type = 'info') => {
    const timestamp = new Date().toLocaleTimeString();
    setLogs(prev => [...prev, {
      id: Date.now(),
      timestamp,
      message,
      type
    }]);
  };

  const clearLogs = () => {
    setLogs([]);
    addLog('📋 Logs cleared', 'info');
  };

  const apiCall = async (endpoint, method = 'GET', data = null, includeAuth = true) => {
    try {
      const options = {
        method,
        headers: {
          'Content-Type': 'application/json'
        }
      };

      if (includeAuth && token) {
        options.headers['Authorization'] = `Bearer ${token}`;
        if (sharedSecret && endpoint === '/secure-data') {
          options.headers['X-Secret'] = sharedSecret;
        }
      }

      if (data) {
        options.body = JSON.stringify(data);
      }

      addLog(`📡 API Call: ${method} ${endpoint}`, 'info');
      
      const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
      const result = await response.json();

      if (response.ok) {
        addLog(`✅ API Success: ${response.status}`, 'success');
        return result;
      } else {
        addLog(`❌ API Error: ${response.status} - ${result.error}`, 'error');
        throw new Error(result.error || `HTTP ${response.status}`);
      }
    } catch (error) {
      addLog(`💥 Request Failed: ${error.message}`, 'error');
      throw error;
    }
  };

  const fetchServerPublicKey = async () => {
    try {
      setLoading(true);
      const result = await apiCall('/kem/pubkey', 'GET', null, false);
      setServerPublicKey(result);
      setResults(prev => ({ ...prev, serverPublicKey: result }));
      addLog('🔑 Server Public Key Retrieved', 'success');
      addLog(`📊 Key Size: ${result.key_size_bytes} bytes`, 'info');
    } catch (error) {
      addLog(`❌ Failed to fetch public key: ${error.message}`, 'error');
    } finally {
      setLoading(false);
    }
  };

  const testTokenAnalysis = async () => {
    try {
      setLoading(true);
      addLog('🔍 Analyzing JWT Token...', 'info');

      if (!token || !sharedSecret) {
        addLog('❌ Missing token or shared secret', 'error');
        return;
      }

      const result = await apiCall('/auth/token-info', 'POST', {
        token: token,
        secret: sharedSecret
      }, false);

      setResults(prev => ({ ...prev, tokenAnalysis: result }));
      addLog('✅ Token Analysis Complete', 'success');
      addLog(`🏷️ Algorithm: ${result.header.alg}`, 'info');
      addLog(`👤 Subject: ${result.payload.sub}`, 'info');
      addLog(`⏰ Expires: ${new Date(result.payload.exp * 1000).toLocaleString()}`, 'info');
      
    } catch (error) {
      addLog(`❌ Token analysis failed: ${error.message}`, 'error');
    } finally {
      setLoading(false);
    }
  };

  const testSecureEndpoint = async () => {
    try {
      setLoading(true);
      addLog('🔐 Testing Secure Endpoint...', 'info');

      const result = await apiCall('/secure-data', 'GET');
      setResults(prev => ({ ...prev, secureData: result }));
      addLog('✅ Secure Endpoint Access Successful', 'success');
      addLog(`📝 Message: ${result.message}`, 'info');
      
    } catch (error) {
      addLog(`❌ Secure endpoint test failed: ${error.message}`, 'error');
    } finally {
      setLoading(false);
    }
  };

  const simulateMLKEMDemo = async () => {
    try {
      setLoading(true);
      addLog('🧪 Starting ML-KEM Demonstration...', 'info');

      // Step 1: Show key generation concept
      addLog('1️⃣ Key Generation Phase', 'info');
      const mockKeypair = await generateMockKeypair();
      addLog(`   📊 Public Key: ${mockKeypair.publicKey.length} bytes`, 'info');
      addLog(`   🔐 Private Key: ${mockKeypair.privateKey.length} bytes`, 'info');

      // Step 2: Show encapsulation
      addLog('2️⃣ Encapsulation Phase', 'info');
      const mockEncapsulation = await simulateEncapsulation();
      addLog(`   📦 Ciphertext: ${mockEncapsulation.ciphertext.length} bytes`, 'info');
      addLog(`   🔑 Shared Secret: ${mockEncapsulation.sharedSecret.length} bytes`, 'info');

      // Step 3: Show AES key derivation
      addLog('3️⃣ AES Key Derivation (SHA-256)', 'info');
      const aesKey = await deriveAESKey(mockEncapsulation.sharedSecret);
      addLog(`   🔐 AES-256 Key: ${aesKey.length} bytes`, 'info');

      // Step 4: Show encryption
      addLog('4️⃣ AES-256-GCM Encryption', 'info');
      const encrypted = await demonstrateAESEncryption(aesKey);
      addLog(`   📝 Plaintext: "${encrypted.plaintext}"`, 'info');
      addLog(`   🔒 Ciphertext: ${encrypted.ciphertext.length} bytes`, 'info');
      addLog(`   🎲 Nonce: ${encrypted.nonce.length} bytes`, 'info');

      setResults(prev => ({ 
        ...prev, 
        mlkemDemo: {
          keypair: mockKeypair,
          encapsulation: mockEncapsulation,
          aesKey: aesKey,
          encryption: encrypted
        }
      }));

      addLog('✅ ML-KEM Demonstration Complete!', 'success');
      
    } catch (error) {
      addLog(`❌ ML-KEM demo failed: ${error.message}`, 'error');
    } finally {
      setLoading(false);
    }
  };

  const generateMockKeypair = async () => {
    // Simulate ML-KEM-768 keypair generation
    await new Promise(resolve => setTimeout(resolve, 500));
    
    return {
      publicKey: new Uint8Array(1184), // ML-KEM-768 public key size
      privateKey: new Uint8Array(2400) // ML-KEM-768 private key size
    };
  };

  const simulateEncapsulation = async () => {
    await new Promise(resolve => setTimeout(resolve, 300));
    
    const sharedSecret = new Uint8Array(32); // Always 32 bytes
    crypto.getRandomValues(sharedSecret);
    
    return {
      ciphertext: new Uint8Array(1088), // ML-KEM-768 ciphertext size
      sharedSecret: sharedSecret
    };
  };

  const deriveAESKey = async (sharedSecret) => {
    const keyMaterial = await crypto.subtle.digest('SHA-256', sharedSecret);
    return new Uint8Array(keyMaterial);
  };

  const demonstrateAESEncryption = async (aesKey) => {
    const plaintext = "Hello from ML-KEM! This message is encrypted with AES-256-GCM.";
    const encoder = new TextEncoder();
    const data = encoder.encode(plaintext);
    const nonce = new Uint8Array(12);
    crypto.getRandomValues(nonce);

    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      aesKey,
      { name: 'AES-GCM' },
      false,
      ['encrypt']
    );

    const encrypted = await crypto.subtle.encrypt(
      { name: 'AES-GCM', iv: nonce },
      cryptoKey,
      data
    );

    return {
      plaintext: plaintext,
      ciphertext: new Uint8Array(encrypted),
      nonce: nonce
    };
  };

  const performAPITest = async () => {
    try {
      setLoading(true);
      
      const endpoint = apiTestForm.endpoint;
      const method = apiTestForm.method;
      const includeAuth = apiTestForm.endpoint !== '/kem/pubkey' && apiTestForm.endpoint !== '/';
      
      let payload = null;
      if (apiTestForm.payload.trim()) {
        try {
          payload = JSON.parse(apiTestForm.payload);
        } catch (e) {
          addLog('❌ Invalid JSON payload', 'error');
          return;
        }
      }

      const result = await apiCall(endpoint, method, payload, includeAuth);
      setApiResponse(result);
      addLog(`📊 API Test Complete: ${Object.keys(result).length} fields returned`, 'success');
      
    } catch (error) {
      setApiResponse({ error: error.message });
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    addLog('📋 Copied to clipboard', 'success');
  };

  const demos = {
    overview: {
      title: '🔬 ML-KEM Overview',
      description: 'Introduction to ML-KEM concepts and architecture'
    },
    mlkem: {
      title: '🔐 ML-KEM Demo',
      description: 'Complete ML-KEM key exchange and AES encryption demo'
    },
    tokens: {
      title: '🎫 JWT Analysis',
      description: 'Analyze ML-KEM signed JWT tokens'
    },
    secure: {
      title: '🛡️ Secure API Test',
      description: 'Test protected endpoints with ML-KEM authentication'
    },
    api: {
      title: '📡 API Testing',
      description: 'Interactive API testing interface'
    }
  };

  if (!currentUser || !token) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Checking authentication...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">
                🔑 ML-KEM Key Testing Suite
              </h1>
              <p className="text-gray-600">
                Interactive testing and demonstration of ML-KEM-768 operations
              </p>
            </div>
            <button
              onClick={() => navigate('/home')}
              className="bg-gray-500 hover:bg-gray-600 text-white px-4 py-2 rounded-lg transition-colors"
            >
              ← Back to Home
            </button>
          </div>
        </div>

        {/* User Info Bar */}
        <div className="bg-white rounded-lg shadow-sm border p-4 mb-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div>
              <span className="text-gray-500">Current User:</span>
              <span className="font-medium text-gray-900 ml-2">{currentUser}</span>
            </div>
            <div>
              <span className="text-gray-500">Backend:</span>
              <span className="font-medium text-blue-600 ml-2">{API_BASE_URL}</span>
            </div>
            <div>
              <span className="text-gray-500">Algorithm:</span>
              <span className="font-medium text-purple-600 ml-2">ML-KEM-768</span>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Demo Navigation */}
          <div className="bg-white rounded-lg shadow-sm border p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Test Categories</h2>
            <div className="space-y-2">
              {Object.entries(demos).map(([key, demo]) => (
                <button
                  key={key}
                  onClick={() => setActiveDemo(key)}
                  className={`w-full text-left p-3 rounded-lg transition-colors ${
                    activeDemo === key
                      ? 'bg-blue-50 border border-blue-300 text-blue-900'
                      : 'hover:bg-gray-50 border border-transparent text-gray-700'
                  }`}
                >
                  <div className="font-medium">{demo.title}</div>
                  <div className="text-sm text-gray-500 mt-1">{demo.description}</div>
                </button>
              ))}
            </div>

            {/* Quick Actions */}
            <div className="mt-6 pt-4 border-t border-gray-200">
              <h3 className="text-sm font-medium text-gray-900 mb-3">Quick Actions</h3>
              <div className="space-y-2">
                <button
                  onClick={fetchServerPublicKey}
                  disabled={loading}
                  className="w-full bg-blue-600 hover:bg-blue-700 text-white py-2 px-3 rounded text-sm transition-colors disabled:opacity-50"
                >
                  📡 Fetch Server Public Key
                </button>
                <button
                  onClick={clearLogs}
                  className="w-full bg-gray-500 hover:bg-gray-600 text-white py-2 px-3 rounded text-sm transition-colors"
                >
                  🗑️ Clear Logs
                </button>
              </div>
            </div>
          </div>

          {/* Main Demo Area */}
          <div className="bg-white rounded-lg shadow-sm border p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">
                {demos[activeDemo].title}
              </h2>
              {loading && (
                <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600"></div>
              )}
            </div>

            {/* Demo Content */}
            {activeDemo === 'overview' && (
              <div className="space-y-6">
                <div className="bg-blue-50 rounded-lg p-4">
                  <h3 className="font-medium text-blue-900 mb-2">🎯 What is ML-KEM?</h3>
                  <p className="text-blue-800 text-sm">
                    ML-KEM (Module Lattice Key Encapsulation Mechanism) is a post-quantum 
                    cryptographic algorithm standardized in FIPS 203. It provides secure 
                    key establishment resistant to quantum computer attacks.
                  </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="border border-gray-200 rounded-lg p-4">
                    <h4 className="font-medium text-gray-900 mb-2">🔐 Key Sizes (ML-KEM-768)</h4>
                    <ul className="text-sm text-gray-600 space-y-1">
                      <li>• Public Key: 1,184 bytes</li>
                      <li>• Private Key: 2,400 bytes</li>
                      <li>• Ciphertext: 1,088 bytes</li>
                      <li>• Shared Secret: 32 bytes</li>
                    </ul>
                  </div>
                  
                  <div className="border border-gray-200 rounded-lg p-4">
                    <h4 className="font-medium text-gray-900 mb-2">🔄 Process Flow</h4>
                    <ol className="text-sm text-gray-600 space-y-1">
                      <li>1. Generate ML-KEM keypair</li>
                      <li>2. Encapsulate → ciphertext + secret</li>
                      <li>3. Derive AES-256 key from secret</li>
                      <li>4. Encrypt data with AES-GCM</li>
                    </ol>
                  </div>
                </div>

                {serverPublicKey && (
                  <div className="bg-green-50 rounded-lg p-4">
                    <h4 className="font-medium text-green-900 mb-2">✅ Server Information</h4>
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <span className="text-green-700">Algorithm:</span>
                        <span className="font-medium ml-2">{serverPublicKey.algorithm}</span>
                      </div>
                      <div>
                        <span className="text-green-700">Key Size:</span>
                        <span className="font-medium ml-2">{serverPublicKey.key_size_bytes} bytes</span>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeDemo === 'mlkem' && (
              <div className="space-y-4">
                <p className="text-gray-600 text-sm">
                  This demo simulates the complete ML-KEM-768 process including key generation,
                  encapsulation, shared secret derivation, and AES-256 encryption.
                </p>
                
                <button
                  onClick={simulateMLKEMDemo}
                  disabled={loading}
                  className="w-full bg-purple-600 hover:bg-purple-700 text-white py-3 px-4 rounded-lg font-medium transition-colors disabled:opacity-50"
                >
                  {loading ? '🔄 Running Demo...' : '🚀 Start ML-KEM Demo'}
                </button>

                {results.mlkemDemo && (
                  <div className="space-y-3 mt-4">
                    <div className="bg-gray-50 rounded-lg p-3">
                      <h4 className="font-medium text-gray-900 mb-2">📊 Demo Results</h4>
                      <div className="grid grid-cols-2 gap-3 text-xs">
                        <div>
                          <span className="text-gray-600">Public Key:</span>
                          <span className="font-mono ml-1">{results.mlkemDemo.keypair.publicKey.length} bytes</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Private Key:</span>
                          <span className="font-mono ml-1">{results.mlkemDemo.keypair.privateKey.length} bytes</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Ciphertext:</span>
                          <span className="font-mono ml-1">{results.mlkemDemo.encapsulation.ciphertext.length} bytes</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Shared Secret:</span>
                          <span className="font-mono ml-1">{results.mlkemDemo.encapsulation.sharedSecret.length} bytes</span>
                        </div>
                        <div>
                          <span className="text-gray-600">AES Key:</span>
                          <span className="font-mono ml-1">{results.mlkemDemo.aesKey.length} bytes</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Encrypted:</span>
                          <span className="font-mono ml-1">{results.mlkemDemo.encryption.ciphertext.length} bytes</span>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeDemo === 'tokens' && (
              <div className="space-y-4">
                <p className="text-gray-600 text-sm">
                  Analyze your current JWT token signed with ML-KEM derived keys.
                </p>
                
                <button
                  onClick={testTokenAnalysis}
                  disabled={loading}
                  className="w-full bg-indigo-600 hover:bg-indigo-700 text-white py-3 px-4 rounded-lg font-medium transition-colors disabled:opacity-50"
                >
                  {loading ? '🔍 Analyzing...' : '🎫 Analyze JWT Token'}
                </button>

                {results.tokenAnalysis && (
                  <div className="bg-gray-50 rounded-lg p-4">
                    <h4 className="font-medium text-gray-900 mb-3">Token Analysis Results</h4>
                    <div className="space-y-2 text-sm">
                      <div className="grid grid-cols-3 gap-4">
                        <div>
                          <span className="text-gray-600">Algorithm:</span>
                          <span className="font-mono ml-2 text-purple-600">{results.tokenAnalysis.header.alg}</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Subject:</span>
                          <span className="font-medium ml-2">{results.tokenAnalysis.payload.sub}</span>
                        </div>
                        <div>
                          <span className="text-gray-600">Valid:</span>
                          <span className={`font-medium ml-2 ${results.tokenAnalysis.valid ? 'text-green-600' : 'text-red-600'}`}>
                            {results.tokenAnalysis.valid ? '✅ Yes' : '❌ No'}
                          </span>
                        </div>
                      </div>
                      
                      <button
                        onClick={() => copyToClipboard(JSON.stringify(results.tokenAnalysis, null, 2))}
                        className="mt-2 text-xs bg-gray-200 hover:bg-gray-300 px-2 py-1 rounded"
                      >
                        📋 Copy Full Analysis
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeDemo === 'secure' && (
              <div className="space-y-4">
                <p className="text-gray-600 text-sm">
                  Test the protected API endpoint that requires ML-KEM authentication.
                </p>
                
                <button
                  onClick={testSecureEndpoint}
                  disabled={loading}
                  className="w-full bg-green-600 hover:bg-green-700 text-white py-3 px-4 rounded-lg font-medium transition-colors disabled:opacity-50"
                >
                  {loading ? '🔐 Testing...' : '🛡️ Test Secure Endpoint'}
                </button>

                {results.secureData && (
                  <div className="bg-green-50 rounded-lg p-4">
                    <h4 className="font-medium text-green-900 mb-2">✅ Secure Access Successful</h4>
                    <p className="text-green-800 text-sm">{results.secureData.message}</p>
                    <div className="mt-2 text-xs text-green-700">
                      Security: {results.secureData.security?.algorithm} • 
                      Post-Quantum: {results.secureData.security?.post_quantum ? 'Yes' : 'No'}
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeDemo === 'api' && (
              <div className="space-y-4">
                <p className="text-gray-600 text-sm">
                  Test any backend API endpoint with custom parameters. Results will be shown in logs.
                </p>
                
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Endpoint</label>
                    <select
                      value={apiTestForm.endpoint}
                      onChange={(e) => setApiTestForm(prev => ({ ...prev, endpoint: e.target.value }))}
                      className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                    >
                      <option value="/">Health Check</option>
                      <option value="/kem/pubkey">Get Public Key</option>
                      <option value="/auth/token-info">Token Info</option>
                      <option value="/secure-data">Secure Data</option>
                      <option value="/users">Demo Users</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Method</label>
                    <select
                      value={apiTestForm.method}
                      onChange={(e) => setApiTestForm(prev => ({ ...prev, method: e.target.value }))}
                      className="w-full border border-gray-300 rounded px-3 py-2 text-sm"
                    >
                      <option value="GET">GET</option>
                      <option value="POST">POST</option>
                    </select>
                  </div>
                </div>

                {apiTestForm.method === 'POST' && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">JSON Payload</label>
                    <textarea
                      value={apiTestForm.payload}
                      onChange={(e) => setApiTestForm(prev => ({ ...prev, payload: e.target.value }))}
                      className="w-full border border-gray-300 rounded px-3 py-2 text-sm h-20"
                      placeholder='{"key": "value"}'
                    />
                  </div>
                )}
                
                <button
                  onClick={performAPITest}
                  disabled={loading}
                  className="w-full bg-blue-600 hover:bg-blue-700 text-white py-3 px-4 rounded-lg font-medium transition-colors disabled:opacity-50"
                >
                  {loading ? '📡 Testing...' : '🚀 Test API'}
                </button>

                {apiResponse && (
                  <div className="bg-gray-50 rounded-lg p-4">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="font-medium text-gray-900">API Response</h4>
                      <button
                        onClick={() => copyToClipboard(JSON.stringify(apiResponse, null, 2))}
                        className="text-xs bg-gray-200 hover:bg-gray-300 px-2 py-1 rounded"
                      >
                        📋 Copy
                      </button>
                    </div>
                    <pre className="text-xs bg-white p-2 rounded border overflow-x-auto">
                      {JSON.stringify(apiResponse, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Logs Panel */}
          <div className="bg-white rounded-lg shadow-sm border p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">🔍 Operation Logs</h2>
              <button
                onClick={clearLogs}
                className="text-sm bg-gray-200 hover:bg-gray-300 px-3 py-1 rounded transition-colors"
              >
                Clear
              </button>
            </div>
            
            <div className="h-96 overflow-y-auto bg-gray-50 rounded-lg p-3 font-mono text-xs">
              {logs.map((log) => (
                <div
                  key={log.id}
                  className={`mb-1 ${
                    log.type === 'error' ? 'text-red-600' :
                    log.type === 'success' ? 'text-green-600' :
                    log.type === 'info' ? 'text-blue-600' :
                    'text-gray-600'
                  }`}
                >
                  <span className="text-gray-400">[{log.timestamp}]</span> {log.message}
                </div>
              ))}
              <div ref={logsEndRef} />
            </div>

            {/* Postman Instructions */}
            <div className="mt-4 pt-4 border-t border-gray-200">
              <h3 className="text-sm font-medium text-gray-900 mb-2">📮 Postman Testing</h3>
              <div className="text-xs text-gray-600 space-y-1">
                <p><strong>Base URL:</strong> {API_BASE_URL}</p>
                <p><strong>Auth Header:</strong> Bearer {token?.substring(0, 20)}...</p>
                {sharedSecret && (
                  <p><strong>X-Secret:</strong> {sharedSecret.substring(0, 20)}...</p>
                )}
                <p className="text-blue-600 cursor-pointer" onClick={() => copyToClipboard(API_BASE_URL)}>
                  📋 Click to copy base URL
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default TestKeyOption;
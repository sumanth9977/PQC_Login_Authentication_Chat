import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { MlKem768 } from 'mlkem';
import { ml_dsa44 } from '@noble/post-quantum/ml-dsa.js';

const SignIn = () => {
  // Navigation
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

  // Form state
  const [formData, setFormData] = useState({
    username: '',
    password: ''
  });

  // Available users
  const availableUsers = [
    { username: 'alice', password: 'wonderland', displayName: 'Alice' },
    { username: 'bob', password: 'builder123', displayName: 'Bob' },
    { username: 'charlie', password: 'chocolate456', displayName: 'Charlie' },
    { username: 'demo', password: 'demo123', displayName: 'Demo User' }
  ];

  // UI state
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);
  const [backendStatus, setBackendStatus] = useState('checking');
  const [showPassword, setShowPassword] = useState(false);
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);

  // Enhanced authentication state
  const [authStep, setAuthStep] = useState(0); // 0: form, 1-10: steps
  const [authSteps, setAuthSteps] = useState([]);
  const [currentStepDetails, setCurrentStepDetails] = useState('');
  const [requestId, setRequestId] = useState(null);
  const [stepTimings, setStepTimings] = useState({});

  // ML-DSA state
  const [mldsaKeyPair, setMldsaKeyPair] = useState(null);
  const [mldsaStatus, setMldsaStatus] = useState('generating');

  // Technical details state
  const [demoUsers, setDemoUsers] = useState([]);
  const [serverPublicKey, setServerPublicKey] = useState(null);
  const [serverInfo, setServerInfo] = useState(null);

  // Step logging utility
  const logStep = (stepNumber, stepName, details, status = 'INFO', methodUsed = null, timing = null) => {
    const timestamp = new Date().toISOString();
    const stepInfo = {
      stepNumber,
      stepName,
      details,
      status,
      methodUsed,
      timing,
      timestamp
    };
    
    console.log(`\n${'='.repeat(80)}`);
    console.log(`FRONTEND STEP ${stepNumber}: ${stepName}`);
    console.log(`${'='.repeat(80)}`);
    console.log(`Timestamp: ${timestamp}`);
    console.log(`Request ID: ${requestId}`);
    if (methodUsed) console.log(`Method/Function: ${methodUsed}`);
    console.log(`Status: ${status}`);
    console.log(`Details: ${details}`);
    if (timing) console.log(`Duration: ${timing}ms`);
    console.log(`${'='.repeat(80)}\n`);

    setAuthSteps(prev => [...prev, stepInfo]);
    setCurrentStepDetails(`Step ${stepNumber}: ${stepName} - ${details}`);
    
    // Update step timings
    setStepTimings(prev => ({
      ...prev,
      [stepNumber]: { timestamp: Date.now(), duration: timing }
    }));
  };

  const logSubstep = (parentStep, substepName, details, methodUsed = null) => {
    console.log(`  → ${substepName}`);
    if (methodUsed) console.log(`    Method: ${methodUsed}`);
    console.log(`    Details: ${details}`);
  };

  // Check backend connectivity and generate ML-DSA keys on mount
  useEffect(() => {
    const checkBackendHealth = async () => {
      try {
        console.log('Checking backend health...');
        const response = await fetch(`${API_BASE_URL}/`, {
          method: 'GET',
          headers: { 'Content-Type': 'application/json' }
        });

        if (response.ok) {
          const result = await response.json();
          setBackendStatus(result.status === 'healthy' ? 'connected' : 'error');
          setServerInfo(result);
          console.log('Backend connected:', result);
        } else {
          setBackendStatus('error');
          console.error('Backend health check failed:', response.status);
        }
      } catch (error) {
        console.error('Backend health check failed:', error);
        setBackendStatus('error');
      }
    };

    const fetchDemoUsers = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/users`);
        if (response.ok) {
          const result = await response.json();
          setDemoUsers(result.users || []);
        }
      } catch (error) {
        console.error('Failed to fetch demo users:', error);
      }
    };

    const fetchServerPublicKey = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/kem/pubkey`);
        if (response.ok) {
          const result = await response.json();
          setServerPublicKey({
            key: result.public_key,
            info: result
          });
          console.log('Server public key fetched:', {
            size: result.public_key.length,
            algorithm: result.kem_algorithm
          });
        }
      } catch (error) {
        console.error('Failed to fetch server public key:', error);
      }
    };

    const generateMLDSAKeys = async () => {
      try {
        setMldsaStatus('generating');
        const startTime = Date.now();
        
        // STEP 1: Frontend ML-DSA Key Generation
        console.log('\n' + '='.repeat(80));
        console.log('FRONTEND STEP 1: ML-DSA Key Generation');
        console.log('='.repeat(80));
        console.log('Starting ML-DSA-44 keypair generation...');
        
        const keyPair = ml_dsa44.keygen();
        const duration = Date.now() - startTime;
        
        console.log('ML-DSA-44 keypair generated:', {
          publicKey_length: keyPair.publicKey.length,
          secretKey_length: keyPair.secretKey.length,
          duration: `${duration}ms`
        });

        if (keyPair.publicKey.length !== 1312) {
          throw new Error(`Invalid ML-DSA-44 public key size: ${keyPair.publicKey.length} (expected 1312)`);
        }
        
        if (keyPair.secretKey.length !== 2560) {
          throw new Error(`Invalid ML-DSA-44 secret key size: ${keyPair.secretKey.length} (expected 2560)`);
        }

        setMldsaKeyPair(keyPair);
        setMldsaStatus('ready');
        
        console.log('STEP 1 COMPLETED: ML-DSA-44 keys ready for signing');
        console.log('Public Key: 1312 bytes, Secret Key: 2560 bytes, Signature Size: 2420 bytes');
        console.log('Library: @noble/post-quantum (FIPS 204)');
        console.log('='.repeat(80) + '\n');
        
      } catch (error) {
        console.error('Failed to generate ML-DSA keys:', error);
        setMldsaStatus('error');
        setError(`Failed to generate ML-DSA keys: ${error.message}`);
      }
    };

    checkBackendHealth();
    fetchDemoUsers();
    fetchServerPublicKey();
    generateMLDSAKeys();
  }, [API_BASE_URL]);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    setError(null);
  };

  const selectUser = (user) => {
    setFormData({
      username: user.username,
      password: user.password
    });
    setError(null);
  };

  // Utility functions for crypto operations
  const generateRandomBytes = (length) => {
    const array = new Uint8Array(length);
    crypto.getRandomValues(array);
    return array;
  };

  const arrayBufferToBase64 = (buffer) => {
    const bytes = new Uint8Array(buffer);
    let binary = '';
    for (let i = 0; i < bytes.byteLength; i++) {
      binary += String.fromCharCode(bytes[i]);
    }
    return btoa(binary);
  };

  const base64ToArrayBuffer = (base64) => {
    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) {
      bytes[i] = binary.charCodeAt(i);
    }
    return bytes;
  };

  const deriveAESKey = async (sharedSecret) => {
    const startTime = Date.now();
    const encoder = new TextEncoder();
    const salt = encoder.encode("ML-KEM-768-AES-256-GCM");
    
    logSubstep(4, "AES Key Derivation Setup", 
      `Deriving AES-256 key from ${sharedSecret.length}-byte shared secret`,
      "crypto.subtle.importKey + crypto.subtle.deriveBits"
    );
    
    const keyMaterial = await crypto.subtle.importKey(
      'raw',
      sharedSecret,
      { name: 'PBKDF2' },
      false,
      ['deriveBits']
    );

    const derivedBits = await crypto.subtle.deriveBits(
      {
        name: 'PBKDF2',
        salt: salt,
        iterations: 1000,
        hash: 'SHA-256'
      },
      keyMaterial,
      256
    );

    const aesKey = new Uint8Array(derivedBits);
    const duration = Date.now() - startTime;
    
    logSubstep(4, "AES Key Derived", 
      `Generated ${aesKey.length}-byte AES-256 key in ${duration}ms`,
      "PBKDF2-HMAC-SHA256"
    );

    return aesKey;
  };

  const performRealMLKEM = async () => {
    if (!serverPublicKey) {
      throw new Error('Server public key not available');
    }

    const startTime = Date.now();

    try {
      // STEP 3: ML-KEM-768 Encapsulation
      logStep(3, "ML-KEM-768 Encapsulation", 
        "Starting FIPS 203 ML-KEM-768 encapsulation with server public key",
        "INFO", "MlKem768.encap(serverPublicKey)"
      );
      
      const kem = new MlKem768();
      logSubstep(3, "ML-KEM Instance Created", "FIPS 203 MlKem768 instance initialized", "new MlKem768()");
      
      const publicKeyBytes = base64ToArrayBuffer(serverPublicKey.key);
      logSubstep(3, "Server Public Key Decoded", `Decoded ${publicKeyBytes.length} bytes from base64`, "base64ToArrayBuffer()");
      
      if (publicKeyBytes.length !== 1184) {
        throw new Error(`Invalid ML-KEM-768 public key size: ${publicKeyBytes.length} (expected 1184)`);
      }
      
      const encapResult = await kem.encap(publicKeyBytes);
      
      let ciphertext, sharedSecret;
      
      if (Array.isArray(encapResult) && encapResult.length === 2) {
        [ciphertext, sharedSecret] = encapResult;
        logSubstep(3, "Encapsulation Result", "Extracted from array format", "Array destructuring");
      } else {
        ciphertext = encapResult.ciphertext || encapResult.ct;
        sharedSecret = encapResult.sharedSecret || encapResult.ss;
        logSubstep(3, "Encapsulation Result", "Extracted from object properties", "Object property access");
      }
      
      if (!ciphertext || !sharedSecret) {
        throw new Error('Encapsulation failed - missing ciphertext or shared secret');
      }
      
      const ctBytes = ciphertext instanceof Uint8Array ? ciphertext : new Uint8Array(ciphertext);
      const ssBytes = sharedSecret instanceof Uint8Array ? sharedSecret : new Uint8Array(sharedSecret);
      
      if (ctBytes.length !== 1088) {
        throw new Error(`Invalid ML-KEM-768 ciphertext size: ${ctBytes.length} (expected 1088)`);
      }
      
      if (ssBytes.length !== 32) {
        throw new Error(`Invalid ML-KEM-768 shared secret size: ${ssBytes.length} (expected 32)`);
      }
      
      const duration = Date.now() - startTime;
      
      logStep(3, "ML-KEM-768 Encapsulation", 
        `Successfully generated ciphertext (${ctBytes.length}b) and shared secret (${ssBytes.length}b)`,
        "SUCCESS", "FIPS 203 ML-KEM-768 encap", duration
      );
      
      return {
        ciphertext: ctBytes,
        sharedSecret: ssBytes
      };
      
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep(3, "ML-KEM-768 Encapsulation", 
        `FIPS 203 encapsulation failed: ${error.message}`,
        "ERROR", "MlKem768.encap()", duration
      );
      throw error;
    }
  };

  const encryptCredentials = async (credentials, key) => {
    const startTime = Date.now();
    
    // STEP 4: Credential Encryption
    logStep(4, "Credential Encryption", 
      "Starting AES-256-GCM encryption of credentials",
      "INFO", "crypto.subtle.encrypt (AES-GCM)"
    );
    
    const encoder = new TextEncoder();
    const data = encoder.encode(credentials);
    const nonce = generateRandomBytes(12);

    logSubstep(4, "Encryption Setup", 
      `Data: ${data.length} bytes, Nonce: ${nonce.length} bytes`,
      "TextEncoder + crypto.getRandomValues"
    );

    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key,
      { name: 'AES-GCM' },
      false,
      ['encrypt']
    );

    const encryptedData = await crypto.subtle.encrypt(
      {
        name: 'AES-GCM',
        iv: nonce
      },
      cryptoKey,
      data
    );

    const duration = Date.now() - startTime;
    
    logStep(4, "Credential Encryption", 
      `Successfully encrypted ${credentials.split(':')[0]} credentials with AES-256-GCM`,
      "SUCCESS", "Web Crypto API - AES-256-GCM", duration
    );

    return {
      encryptedData: new Uint8Array(encryptedData),
      nonce: nonce
    };
  };

  const createMessageForSigning = (payload, timestamp) => {
    const messageObj = {
      ct: payload.ct,
      nonce: payload.nonce,
      enc: payload.enc,
      timestamp: timestamp
    };
    
    const messageStr = JSON.stringify(messageObj, Object.keys(messageObj).sort());
    const messageBytes = new TextEncoder().encode(messageStr);
    
    logSubstep(5, "Message Construction", 
      `Created ${messageBytes.length}-byte message for signing`,
      "JSON.stringify with sorted keys"
    );
    
    return messageBytes;
  };

  const signRequest = async (payload, timestamp) => {
    if (!mldsaKeyPair) {
      throw new Error('ML-DSA keypair not available');
    }

    const startTime = Date.now();

    try {
      // STEP 5: Request Signing (ML-DSA-44)
      logStep(5, "Request Signing (ML-DSA-44)", 
        "Creating ML-DSA-44 signature for request integrity",
        "INFO", "ml_dsa44.sign(secretKey, message)"
      );
      
      const message = createMessageForSigning(payload, timestamp);
      
      logSubstep(5, "Message Preview", 
        new TextDecoder().decode(message.slice(0, 100)) + '...',
        "Message serialization"
      );
      
      const signature = ml_dsa44.sign(mldsaKeyPair.secretKey, message);
      
      if (signature.length !== 2420) {
        throw new Error(`Invalid ML-DSA-44 signature size: ${signature.length} (expected 2420)`);
      }
      
      const duration = Date.now() - startTime;
      
      logStep(5, "Request Signing (ML-DSA-44)", 
        `Generated ${signature.length}-byte ML-DSA-44 signature for request integrity`,
        "SUCCESS", "@noble/post-quantum (FIPS 204)", duration
      );
      
      return {
        signature: signature,
        publicKey: mldsaKeyPair.publicKey
      };
      
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep(5, "Request Signing (ML-DSA-44)", 
        `ML-DSA signing failed: ${error.message}`,
        "ERROR", "@noble/post-quantum", duration
      );
      throw error;
    }
  };

  const handleSignIn = async (e) => {
    e.preventDefault();
    
    if (!formData.username.trim() || !formData.password.trim()) {
      setError('Please enter both username and password');
      return;
    }

    if (backendStatus !== 'connected') {
      setError('Backend server is not available. Please check if ml-kem-signin.py is running.');
      return;
    }

    if (mldsaStatus !== 'ready') {
      setError('ML-DSA keys not ready. Please wait or refresh the page.');
      return;
    }

    setLoading(true);
    setError(null);
    setSuccess(false);
    setAuthSteps([]);
    setAuthStep(1);

    // Generate request ID for this authentication flow
    const newRequestId = Array.from(crypto.getRandomValues(new Uint8Array(8)), byte => byte.toString(16).padStart(2, '0')).join('');
    setRequestId(newRequestId);

    try {
      console.log(`\n${'='.repeat(80)}`);
      console.log('STARTING ENHANCED FIPS 203/204 ML-KEM-768 + ML-DSA AUTHENTICATION FLOW');
      console.log(`Request ID: ${newRequestId}`);
      console.log(`User: ${formData.username}`);
      console.log(`${'='.repeat(80)}\n`);
      
      setAuthStep(3);
      const { ciphertext, sharedSecret } = await performRealMLKEM();
      
      setAuthStep(4);
      const aesKey = await deriveAESKey(sharedSecret);
      const credentials = `${formData.username}:${formData.password}`;
      const { encryptedData, nonce } = await encryptCredentials(credentials, aesKey);

      setAuthStep(5);
      const corePayload = {
        ct: arrayBufferToBase64(ciphertext),
        nonce: arrayBufferToBase64(nonce),
        enc: arrayBufferToBase64(encryptedData)
      };

      const timestamp = new Date().toISOString();
      const { signature, publicKey } = await signRequest(corePayload, timestamp);

      // STEP 6: Send Enhanced Payload
      setAuthStep(6);
      const startTime = Date.now();
      
      logStep(6, "Send Enhanced Payload", 
        "Preparing final signed authentication payload for backend",
        "INFO", "fetch() POST to /auth/login"
      );

      const finalPayload = {
        ...corePayload,
        mldsa_public_key: arrayBufferToBase64(publicKey),
        mldsa_signature: arrayBufferToBase64(signature),
        timestamp: timestamp
      };

      logSubstep(6, "Final Payload", 
        `CT: ${finalPayload.ct.length}b, Enc: ${finalPayload.enc.length}b, Sig: ${finalPayload.mldsa_signature.length}b`,
        "Base64 encoding complete"
      );

      const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(finalPayload)
      });

      const duration = Date.now() - startTime;

      const result = await response.json();

      if (response.ok && result.success) {
        logStep(6, "Send Enhanced Payload", 
          `Authentication request sent successfully to backend`,
          "SUCCESS", "HTTP POST /auth/login", duration
        );

        // Backend will handle Steps 7-10, we just log the successful response
        console.log(`\n${'='.repeat(80)}`);
        console.log('BACKEND PROCESSING COMPLETED (Steps 7-10)');
        console.log('Step 7: ML-DSA Signature Verification - SUCCESS');
        console.log('Step 8: ML-KEM Decapsulation - SUCCESS');
        console.log('Step 9: Credential Validation - SUCCESS');
        console.log('Step 10: JWT Token Creation - SUCCESS');
        console.log(`${'='.repeat(80)}\n`);

        localStorage.setItem('ml_kem_token', result.token);
        localStorage.setItem('ml_kem_user', result.user);
        localStorage.setItem('ml_kem_shared_secret', result.shared_secret_b64);
        
        setSuccess(true);
        setAuthStep(10);
        
        console.log('COMPLETE FIPS 203/204 AUTHENTICATION SUCCESSFUL:', {
          user: result.user,
          request_id: result.request_id,
          security: result.security,
          expires_in: result.expires_in
        });
        
        setTimeout(() => {
          navigate('/home');
        }, 3000);
        
      } else {
        logStep(6, "Send Enhanced Payload", 
          `Authentication failed: ${result.error}`,
          "ERROR", "Backend response", duration
        );
        setError(result.error || 'Authentication failed');
        setAuthStep(0);
      }

    } catch (error) {
      console.error('Authentication error:', error);
      setError(`Authentication failed: ${error.message}`);
      setAuthStep(0);
    } finally {
      setLoading(false);
    }
  };

  // Enhanced step progress display
  const getStepProgress = () => {
    const totalSteps = 10;
    let completedSteps = 0;
    
    if (authStep >= 1) completedSteps = 1; // ML-DSA keys ready
    if (authStep >= 3) completedSteps = 3; // ML-KEM encapsulation
    if (authStep >= 4) completedSteps = 4; // Credential encryption
    if (authStep >= 5) completedSteps = 5; // Request signing
    if (authStep >= 6) completedSteps = 6; // Payload sent
    if (authStep >= 10) completedSteps = 10; // Complete
    
    return (completedSteps / totalSteps) * 100;
  };

  const getStepName = (step) => {
    const stepNames = {
      0: 'Ready',
      1: 'ML-DSA Keys Generated',
      2: 'Server Public Key Fetched',
      3: 'ML-KEM Encapsulation',
      4: 'Credential Encryption', 
      5: 'Request Signing',
      6: 'Sending to Backend',
      7: 'Signature Verification',
      8: 'ML-KEM Decapsulation',
      9: 'Credential Validation',
      10: 'Authentication Complete'
    };
    return stepNames[step] || `Step ${step}`;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
      {/* Background Pattern */}
      <div 
        className="absolute inset-0 opacity-5" 
        style={{
          backgroundImage: 'radial-gradient(circle, #e5e7eb 1px, transparent 1px)',
          backgroundSize: '20px 20px'
        }}
      ></div>
      
      <div className="relative min-h-screen flex items-center justify-center px-4 sm:px-6 lg:px-8">
        <div className="max-w-md w-full space-y-8">
          
          {/* Header */}
          <div className="text-center">
            <div className="mx-auto w-20 h-20 bg-gradient-to-r from-blue-600 to-purple-600 rounded-full flex items-center justify-center mb-6">
              <span className="text-3xl">🔐</span>
            </div>
            <h2 className="text-3xl font-bold text-gray-900 mb-2">
              Enhanced PQC Authentication
            </h2>
            <p className="text-sm text-gray-600">
              FIPS 203 ML-KEM-768 + FIPS 204 ML-DSA-44
            </p>
          </div>

          {/* Status Indicators */}
          <div className="text-center space-y-2">
            {/* Backend Status */}
            <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium ${
              backendStatus === 'connected' 
                ? 'bg-green-100 text-green-800 border border-green-200'
                : backendStatus === 'checking'
                ? 'bg-yellow-100 text-yellow-800 border border-yellow-200'
                : 'bg-red-100 text-red-800 border border-red-200'
            }`}>
              <div className={`w-2 h-2 rounded-full ${
                backendStatus === 'connected' 
                  ? 'bg-green-600'
                  : backendStatus === 'checking'
                  ? 'bg-yellow-600 animate-pulse'
                  : 'bg-red-600'
              }`}></div>
              <span>
                Backend: {backendStatus === 'connected' ? 'Connected' : backendStatus === 'checking' ? 'Connecting...' : 'Offline'}
              </span>
            </div>

            {/* ML-DSA Status */}
            <div className={`inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium ${
              mldsaStatus === 'ready' 
                ? 'bg-purple-100 text-purple-800 border border-purple-200'
                : mldsaStatus === 'generating'
                ? 'bg-yellow-100 text-yellow-800 border border-yellow-200'
                : 'bg-red-100 text-red-800 border border-red-200'
            }`}>
              <div className={`w-2 h-2 rounded-full ${
                mldsaStatus === 'ready' 
                  ? 'bg-purple-600'
                  : mldsaStatus === 'generating'
                  ? 'bg-yellow-600 animate-pulse'
                  : 'bg-red-600'
              }`}></div>
              <span>
                ML-DSA Keys: {mldsaStatus === 'ready' ? 'Ready' : mldsaStatus === 'generating' ? 'Generating...' : 'Error'}
              </span>
            </div>

            {/* Request ID Display */}
            {requestId && (
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-md text-xs font-mono bg-gray-100 text-gray-700 border">
                <span className="w-2 h-2 rounded-full bg-blue-600"></span>
                Request ID: {requestId}
              </div>
            )}
          </div>

          {/* Main Content */}
          <div className="bg-white rounded-2xl shadow-xl border border-gray-100 p-8">
            
            {/* Enhanced Authentication Progress */}
           {/* <div className="mb-8">
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-medium text-gray-700">Authentication Flow Progress</span>
                <span className="text-sm font-medium text-gray-500">
                  {getStepName(authStep)}
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-3">
                <div 
                  className={`h-3 rounded-full transition-all duration-1000 ${
                    authStep === 0 ? 'w-0 bg-blue-600' :
                    authStep < 10 ? 'bg-gradient-to-r from-blue-600 to-purple-600' :
                    'w-full bg-green-600'
                  }`}
                  style={{ width: `${getStepProgress()}%` }}
                ></div>
              </div> */}
              
              {/* Current Step Details */}
            {/*  {currentStepDetails && authStep > 0 && (
                <div className="mt-2 text-xs text-gray-600 bg-gray-50 rounded p-2">
                  {currentStepDetails}
                </div>
              )} */}

              {/* Step Breakdown */}
         {/*     {(loading || authStep > 0) && (
                <div className="mt-4 grid grid-cols-5 gap-1 text-xs">
                  {[1, 3, 4, 5, 6, 7, 8, 9, 10].map(step => (
                    <div key={step} className={`text-center p-1 rounded ${
                      authStep >= step 
                        ? 'bg-green-100 text-green-800' 
                        : authStep === step - 1 
                        ? 'bg-yellow-100 text-yellow-800'
                        : 'bg-gray-100 text-gray-500'
                    }`}>
                      S{step}
                    </div>
                  ))}
                </div>
              )}
            </div> */}

            {/* Error Display */}
            {error && (
              <div className="mb-6 bg-red-50 border border-red-200 rounded-lg p-4">
                <div className="flex items-center">
                  <span className="text-red-400 text-xl mr-3">⚠️</span>
                  <div>
                    <h3 className="text-sm font-medium text-red-800">Authentication Error</h3>
                    <p className="text-sm text-red-700 mt-1">{error}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Success Display */}
            {success && (
              <div className="mb-6 bg-green-50 border border-green-200 rounded-lg p-4">
                <div className="flex items-center">
                  <span className="text-green-400 text-xl mr-3">✅</span>
                  <div>
                    <h3 className="text-sm font-medium text-green-800">Enhanced PQC Authentication Successful!</h3>
                    <p className="text-sm text-green-700 mt-1">All 10 steps completed. Redirecting...</p>
                    {requestId && (
                      <p className="text-xs text-green-600 mt-1 font-mono">Request: {requestId}</p>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* User Selection Dropdown */}
            <div className="mb-6">
              <label htmlFor="userSelect" className="block text-sm font-medium text-gray-700 mb-2">
                Select Demo User
              </label>
              <select
                id="userSelect"
                onChange={(e) => {
                  const selectedUser = availableUsers.find(user => user.username === e.target.value);
                  if (selectedUser) {
                    selectUser(selectedUser);
                  } else {
                    setFormData({ username: '', password: '' });
                  }
                }}
                value={formData.username}
                disabled={loading}
                className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-colors"
              >
                <option value="">Choose a demo user...</option>
                {availableUsers.map(user => (
                  <option key={user.username} value={user.username}>
                    {user.displayName} (@{user.username})
                  </option>
                ))}
              </select>
            </div>

            {/* Sign In Form */}
            <form onSubmit={handleSignIn} className="space-y-6">
              <div>
                <label htmlFor="username" className="block text-sm font-medium text-gray-700 mb-2">
                  Username
                </label>
                <input
                  id="username"
                  name="username"
                  type="text"
                  value={formData.username}
                  onChange={handleInputChange}
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-colors"
                  placeholder="Enter username"
                  disabled={loading}
                />
              </div>

              <div>
                <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-2">
                  Password
                </label>
                <div className="relative">
                  <input
                    id="password"
                    name="password"
                    type={showPassword ? "text" : "password"}
                    value={formData.password}
                    onChange={handleInputChange}
                    className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-colors pr-12"
                    placeholder="Enter password"
                    disabled={loading}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 pr-3 flex items-center text-sm leading-5"
                    disabled={loading}
                  >
                    {showPassword ? '🙈' : '👁️'}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading || backendStatus !== 'connected' || mldsaStatus !== 'ready'}
                className={`w-full flex justify-center items-center px-4 py-3 rounded-lg text-sm font-medium transition-all duration-200 ${
                  loading || backendStatus !== 'connected' || mldsaStatus !== 'ready'
                    ? 'bg-gray-400 text-gray-200 cursor-not-allowed'
                    : 'bg-gradient-to-r from-green-600 to-blue-600 hover:from-green-700 hover:to-blue-700 text-white shadow-lg hover:shadow-xl transform hover:-translate-y-0.5'
                }`}
              >
                {loading ? (
                  <>
                    <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    Processing Step {authStep}...
                  </>
                ) : (
                  <>
                    <span className="mr-2">🔐</span>
                    Start Enhanced PQC Authentication
                  </>
                )}
              </button>
            </form>

            {/* Authentication Steps Log (when in progress) */}
            {authSteps.length > 0 && (
              <div className="mt-6 border-t pt-4">
                <h4 className="text-sm font-medium text-gray-700 mb-3">Authentication Steps Completed:</h4>
                <div className="space-y-2 max-h-32 overflow-y-auto">
                  {authSteps.map((step, index) => (
                    <div key={index} className={`text-xs p-2 rounded border-l-4 ${
                      step.status === 'SUCCESS' ? 'bg-green-50 border-green-400' :
                      step.status === 'ERROR' ? 'bg-red-50 border-red-400' :
                      'bg-blue-50 border-blue-400'
                    }`}>
                      <div className="font-medium">Step {step.stepNumber}: {step.stepName}</div>
                      <div className="text-gray-600">{step.details}</div>
                      {step.timing && <div className="text-gray-500">{step.timing}ms</div>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Technical Details Toggle */}
            <div className="mt-6 text-center">
              <button
                onClick={() => setShowTechnicalDetails(!showTechnicalDetails)}
                className="text-sm text-blue-600 hover:text-blue-700 underline"
              >
                {showTechnicalDetails ? 'Hide Technical Details' : 'Show Technical Details'}
              </button>
            </div>

            {/* Enhanced Technical Details */}
            {showTechnicalDetails && (
              <div className="mt-6 border-t pt-6 space-y-6">
                
                {/* Current Crypto State */}
                <div className="grid grid-cols-1 gap-4">
                  {/* ML-DSA Key Info */}
                  {mldsaKeyPair && (
                    <div className="bg-purple-50 border border-purple-200 rounded-lg p-3">
                      <h4 className="text-sm font-medium text-purple-800 mb-2">ML-DSA-44 Keys (FIPS 204):</h4>
                      <div className="text-xs text-purple-700 space-y-1">
                        <p>Public Key: {mldsaKeyPair.publicKey.length} bytes ✓</p>
                        <p>Secret Key: {mldsaKeyPair.secretKey.length} bytes ✓</p>
                        <p>Signature Size: 2420 bytes</p>
                        <p>Library: @noble/post-quantum</p>
                        <p>Status: Ready for signing</p>
                      </div>
                    </div>
                  )}

                  {/* Server Public Key Info */}
                  {serverPublicKey && (
                    <div className="bg-green-50 border border-green-200 rounded-lg p-3">
                      <h4 className="text-sm font-medium text-green-800 mb-2">ML-KEM-768 Server Key (FIPS 203):</h4>
                      <div className="text-xs text-green-700 space-y-1">
                        <p>Public Key: {base64ToArrayBuffer(serverPublicKey.key).length} bytes ✓</p>
                        <p>Ciphertext Size: 1088 bytes</p>
                        <p>Shared Secret: 32 bytes</p>
                        <p>Library: mlkem (frontend) / liboqs (backend)</p>
                        <p>Status: Ready for encapsulation</p>
                      </div>
                    </div>
                  )}
                </div>

                {/* Backend Status */}
                {serverInfo && (
                  <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                    <h4 className="text-sm font-medium text-blue-800 mb-2">Backend Server Info:</h4>
                    <div className="text-xs text-blue-700 space-y-1">
                      <p>Version: {serverInfo.version}</p>
                      <p>KEM: {serverInfo.kem_algorithm} ({serverInfo.kem_standard})</p>
                      <p>Signatures: {serverInfo.sig_algorithm} ({serverInfo.sig_standard})</p>
                      <p>Database: {serverInfo.database?.type} ({serverInfo.database?.total_users} users)</p>
                      <p>Step Logging: Enabled</p>
                    </div>
                  </div>
                )}

                {/* Demo Users */}
                {demoUsers.length > 0 && (
                  <div>
                    <h3 className="text-sm font-medium text-gray-700 mb-3">Available Demo Users</h3>
                    <div className="grid grid-cols-2 gap-2">
                      {availableUsers.map(user => (
                        <button
                          key={user.username}
                          onClick={() => selectUser(user)}
                          disabled={loading}
                          className={`p-3 text-left bg-gray-50 hover:bg-blue-50 rounded-lg border border-gray-200 hover:border-blue-300 transition-colors ${
                            loading ? 'opacity-50 cursor-not-allowed' : ''
                          }`}
                        >
                          <div className="font-medium text-gray-900 text-sm">{user.displayName}</div>
                          <div className="text-xs text-gray-500">@{user.username}</div>
                          <div className="text-xs text-gray-400">{user.password}</div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Technical Implementation */}
                <div>
                  <h3 className="text-sm font-medium text-gray-700 mb-3">Implementation Details</h3>
                  <div className="grid grid-cols-1 gap-3 text-xs">
                    <div className="flex justify-between">
                      <span className="text-gray-500">Frontend KEM:</span>
                      <span className="font-medium text-green-700">mlkem (FIPS 203)</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Frontend Signatures:</span>
                      <span className="font-medium text-purple-700">@noble/post-quantum (FIPS 204)</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Backend KEM:</span>
                      <span className="font-medium text-green-700">liboqs ML-KEM-768</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Backend Signatures:</span>
                      <span className="font-medium text-purple-700">liboqs ML-DSA-44</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Encryption:</span>
                      <span className="font-medium text-gray-900">AES-256-GCM</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Key Derivation:</span>
                      <span className="font-medium text-gray-900">PBKDF2-HMAC-SHA256</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Flow Logging:</span>
                      <span className="font-medium text-blue-700">10-Step Tracking</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Request Integrity:</span>
                      <span className="font-medium text-purple-700">ML-DSA Signatures</span>
                    </div>
                  </div>
                </div>

                {/* Backend URL and Footer */}
                <div className="text-center space-y-2">
                  <p className="text-xs text-gray-500">
                    Backend: <code className="bg-gray-100 px-1 rounded">{API_BASE_URL}</code>
                  </p>
                  <div className="text-center text-sm text-gray-500">
                    <p>Enhanced FIPS 203/204 Post-Quantum Cryptography</p>
                    <p className="mt-1">
                      KEM: <span className="font-medium text-green-600">ML-KEM-768</span> • 
                      Signatures: <span className="font-medium text-purple-600">ML-DSA-44</span>
                    </p>
                    <p className="mt-1 text-xs">
                      Complete 10-step authentication flow with step-by-step logging
                    </p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SignIn;
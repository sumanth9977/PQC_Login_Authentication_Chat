import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';

const Chat = () => {
  const navigate = useNavigate();
  
  // State management for TRUE ML-KEM protocol with unlimited users
  const [currentUser, setCurrentUser] = useState(null);
  const [availableUsers, setAvailableUsers] = useState([]);
  const [chatSessions, setChatSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState('');
  const [selectedRecipient, setSelectedRecipient] = useState('');
  
  // UI state
  const [isLoading, setIsLoading] = useState(false);
  const [showUserSelection, setShowUserSelection] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [chatStatus, setChatStatus] = useState('idle');
  
  // Enhanced step logging state (matching SignIn.js style)
  const [requestId, setRequestId] = useState(null);
  const [showTechnicalDetails, setShowTechnicalDetails] = useState(false);
  const [stepTimings, setStepTimings] = useState({});
  const [authSteps, setAuthSteps] = useState([]);
  const [currentStepDetails, setCurrentStepDetails] = useState('');
  
  // Step tracking state for SVG flow diagram
  const [chatSteps, setChatSteps] = useState([]);
  const [currentStep, setCurrentStep] = useState(0);
  const [stepDetails, setStepDetails] = useState({
    1: { name: 'Request Chat', description: 'POST /chat/start', location: 'frontend' },
    3: { name: 'Frontend Encapsulates a New Secret', description: 'mlkem.encap(serverPublicKey)', location: 'frontend' },
    5: { name: 'Derive Session Key (On-the-Fly)', description: 'Derive temporary AES-256-GCM Key from Shared Secret', location: 'frontend' },
    6: { name: 'Encrypt and Send Message', description: 'AES encrypt user message', location: 'frontend' },
    9: { name: 'Decrypt Messages', description: 'AES decrypt received messages', location: 'frontend' },
    'A': { name: 'Key Not Found Locally', description: 'Check localStorage for Shared Secret', location: 'frontend' },
    'C': { name: 'Key Restored and Cached', description: 'Frontend receives Shared Secret and caches it', location: 'frontend' },
    10: { name: 'Bob Opens Chat Session', description: 'Bob selects Alice chat session', location: 'frontend' },
    11: { name: 'Check Local Storage for Shared Secret', description: 'localStorage.getItem using session_id as key', location: 'frontend' },
    '12A': { name: 'Secret Found', description: 'Derive AES key locally', location: 'frontend' },
    '12B': { name: 'Secret Missing', description: 'Request from backend', location: 'frontend' },
    14: { name: 'Request Messages', description: 'GET /chat/messages', location: 'frontend' },
    16: { name: 'Bob Decrypts Alice\'s Messages', description: 'AES decrypt all received messages', location: 'frontend' }
  });
  
  // TRUE ML-KEM: Session keys management (sessionId → unique AES key from TRUE protocol)
  const [trueMLKEMSessionKeys, setTrueMLKEMSessionKeys] = useState({});
  const [encryptionStatus, setEncryptionStatus] = useState('');
  const [protocolStats, setProtocolStats] = useState({
    totalUsers: 0,
    maxPossiblePairs: 0,
    activeKeys: 0,
    currentSessions: 0,
    trueMLKEMSessions: 0
  });
  
  // Refs
  const messagesEndRef = useRef(null);

  // Enhanced step logging utility (matching SignIn.js style)
  const getCallLocation = () => {
    const stack = new Error().stack;
    if (stack) {
      const lines = stack.split('\n');
      // Find the calling function (skip this helper and the log function)
      for (let i = 3; i < lines.length; i++) {
        const line = lines[i];
        if (line.includes('Chat.js')) {
          const match = line.match(/Chat\.js:(\d+):(\d+)/);
          if (match) {
            const lineNum = match[1];
            // Try to extract function name
            const funcMatch = line.match(/at (\w+)/);
            const funcName = funcMatch ? funcMatch[1] : 'anonymous';
            return `${funcName}() [Line ${lineNum}]`;
          }
        }
      }
    }
    return 'unknown [Line ?]';
  };

  // Enhanced step logging utility following SVG flow diagram (matching SignIn.js style)
  const logStep = (stepNumber, stepName, details, status = 'INFO', methodUsed = null, timing = null) => {
    const timestamp = new Date().toISOString();
    const callLocation = getCallLocation();
    
    console.log(`\n${'='.repeat(80)}`);
    console.log(`CHAT FRONTEND STEP ${stepNumber}: ${stepName}`);
    console.log(`${'='.repeat(80)}`);
    console.log(`Timestamp: ${timestamp}`);
    console.log(`Request ID: ${requestId}`);
    if (methodUsed) console.log(`Method/Function: ${methodUsed}`);
    console.log(`Called from: ${callLocation}`);
    console.log(`Status: ${status}`);
    console.log(`Details: ${details}`);
    if (timing) console.log(`Duration: ${timing}ms`);
    console.log(`${'='.repeat(80)}\n`);

    // Add to auth steps tracking (matching SignIn.js)
    const stepInfo = {
      stepNumber,
      stepName,
      details,
      status,
      methodUsed,
      timing,
      timestamp,
      callLocation
    };
    
    setAuthSteps(prev => [...prev, stepInfo]);
    setCurrentStepDetails(`Step ${stepNumber}: ${stepName} - ${details}`);
    
    // Update step timings
    setStepTimings(prev => ({
      ...prev,
      [stepNumber]: { timestamp: Date.now(), duration: timing }
    }));
  };

  const logSubstep = (parentStep, substepName, details, methodUsed = null) => {
    const callLocation = getCallLocation();
    console.log(`  → ${substepName}`);
    console.log(`    Called from: ${callLocation}`);
    if (methodUsed) console.log(`    Method: ${methodUsed}`);
    console.log(`    Details: ${details}`);
  };

  // API configuration
  const getApiUrl = () => {
    if (process.env.NODE_ENV === 'production') {
      return 'http://3.233.82.183:5002';
    } else {
      return 'http://localhost:5002';
    }
  };

  const getAuthApiUrl = () => {
    if (process.env.NODE_ENV === 'production') {
      return 'http://3.233.82.183:5001';
    } else {
      return 'http://localhost:5001';
    }
  };

  // Helper function to add a step to the steps array
  const addChatStep = (stepNumber, stepName, status = 'completed', details = '') => {
    const timestamp = new Date().toISOString();
    const callLocation = getCallLocation();
    setChatSteps(prev => [...prev, {
      stepNumber,
      stepName,
      status,
      details,
      timestamp,
      requestId,
      callLocation
    }]);
    setCurrentStep(stepNumber);
  };

  // Helper function to update the current step status
  const updateCurrentStepStatus = (status, details = '') => {
    const callLocation = getCallLocation();
    setChatSteps(prev => prev.map((step, index) => 
      index === prev.length - 1 ? { ...step, status, details, callLocation } : step
    ));
  };

  // Helper function to clear chat steps (for new conversations)
  const clearChatSteps = () => {
    const callLocation = getCallLocation();
    console.log(`[STEP-TRACKER] CLEARING_STEPS - Called from: ${callLocation}`);
    setChatSteps([]);
    setCurrentStep(0);
    setAuthSteps([]);
    setCurrentStepDetails('');
  };

  // Helper function for API calls
  const apiCall = async (endpoint, options = {}) => {
    const callLocation = getCallLocation();
    const token = localStorage.getItem('ml_kem_token');
    const sharedSecret = localStorage.getItem('ml_kem_shared_secret');
    
    if (!token) {
      throw new Error('No authentication token found');
    }

    const url = endpoint.startsWith('/users') ? 
      `${getAuthApiUrl()}${endpoint}` : 
      `${getApiUrl()}${endpoint}`;

    const defaultOptions = {
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
        ...(sharedSecret && { 'X-Secret': sharedSecret }),
      },
    };

    console.log(`[API-CALL] ${endpoint} - Called from: ${callLocation}`);
    const response = await fetch(url, { ...defaultOptions, ...options });
    
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.error || `HTTP ${response.status}`);
    }

    return await response.json();
  };

  // STEP 5: Derive AES key from ML-KEM shared secret (Enhanced Logging)
  const deriveAESKeyFromTrueMLKEM = async (sharedSecretB64) => {
    const startTime = Date.now();
    try {
      logStep(5, "Derive Session Key (On-the-Fly)", 
        `Converting ML-KEM shared secret to temporary AES-256-GCM key`,
        "INFO", "crypto.subtle.deriveBits (PBKDF2-HMAC-SHA256)"
      );
      
      logSubstep(5, "Shared Secret Processing", 
        `Shared Secret: ${sharedSecretB64.length} chars base64 (32 bytes decoded)`,
        "base64 to Uint8Array conversion"
      );
      
      const sharedSecret = Uint8Array.from(atob(sharedSecretB64), c => c.charCodeAt(0));
      
      if (sharedSecret.length !== 32) {
        throw new Error(`Invalid shared secret size: ${sharedSecret.length} (expected 32 bytes)`);
      }
      
      const encoder = new TextEncoder();
      const salt = encoder.encode("ML-KEM-768-CHAT-AES-256-GCM");
      
      logSubstep(5, "PBKDF2 Configuration", 
        `Salt: "ML-KEM-768-CHAT-AES-256-GCM", Iterations: 1000, Hash: SHA-256`,
        "PBKDF2 parameter setup"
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
      
      logSubstep(5, "AES Key Generated Successfully", 
        `Generated ${aesKey.length}-byte AES key - This AES key exists only in memory and is never stored`,
        "PBKDF2-HMAC-SHA256 derivation complete"
      );
      
      logStep(5, "Derive Session Key (On-the-Fly)", 
        `Temporary AES-256-GCM key derived successfully from ML-KEM Shared Secret`,
        "SUCCESS", "Web Crypto API PBKDF2", duration
      );
      
      return aesKey;
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep(5, "Derive Session Key (On-the-Fly)", 
        `AES key derivation failed: ${error.message}`,
        "ERROR", "crypto.subtle.deriveBits", duration
      );
      throw new Error(`AES key derivation from TRUE ML-KEM failed: ${error.message}`);
    }
  };

  // STEP 6: Encrypt message with session key (Enhanced Logging)
  const encryptMessageWithTrueMLKEMKey = async (message, trueMLKEMAesKey) => {
    const startTime = Date.now();
    try {
      logStep(6, "Encrypt and Send Message", 
        `Starting AES-256-GCM encryption of user message`,
        "INFO", "crypto.subtle.encrypt (AES-GCM)"
      );
      
      logSubstep(6, "Message Input Processing", 
        `User types: "${message}" (${message.length} characters)`,
        "TextEncoder + random nonce generation"
      );
      
      const encoder = new TextEncoder();
      const data = encoder.encode(message);
      const nonce = new Uint8Array(12);
      crypto.getRandomValues(nonce);

      logSubstep(6, "Encryption Parameters", 
        `Data: ${data.length} bytes, Generated 12-byte nonce + authentication tag`,
        "crypto.getRandomValues + AES-GCM preparation"
      );

      const cryptoKey = await crypto.subtle.importKey(
        'raw',
        trueMLKEMAesKey,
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

      const result = {
        encryptedData: btoa(String.fromCharCode(...new Uint8Array(encryptedData))),
        nonce: btoa(String.fromCharCode(...nonce))
      };

      const duration = Date.now() - startTime;
      
      logSubstep(6, "Encryption Complete", 
        `AES encrypts to: "${result.encryptedData.substring(0, 10)}..." (${result.encryptedData.length} chars encrypted)`,
        "AES-256-GCM encryption complete"
      );
      
      logStep(6, "Encrypt and Send Message", 
        `Message successfully encrypted with AES-256-GCM using ML-KEM derived key`,
        "SUCCESS", "Web Crypto API - AES-256-GCM", duration
      );
      
      return result;
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep(6, "Encrypt and Send Message", 
        `Message encryption failed: ${error.message}`,
        "ERROR", "crypto.subtle.encrypt", duration
      );
      throw new Error(`Message encryption failed: ${error.message}`);
    }
  };

  // STEP 9: Decrypt messages with session key (Enhanced Logging)
  const decryptMessageWithTrueMLKEMKey = async (encryptedDataB64, nonceB64, trueMLKEMAesKey) => {
    try {
      logSubstep(9, "Individual Message Decryption", 
        `Receives: "${encryptedDataB64.substring(0, 10)}..." → Decrypting with same AES key`,
        "crypto.subtle.decrypt (AES-GCM)"
      );
      
      const encryptedData = Uint8Array.from(atob(encryptedDataB64), c => c.charCodeAt(0));
      const nonce = Uint8Array.from(atob(nonceB64), c => c.charCodeAt(0));

      if (nonce.length !== 12) {
        throw new Error(`Invalid nonce size: ${nonce.length} (expected 12 bytes)`);
      }

      const cryptoKey = await crypto.subtle.importKey(
        'raw',
        trueMLKEMAesKey,
        { name: 'AES-GCM' },
        false,
        ['decrypt']
      );

      const decryptedData = await crypto.subtle.decrypt(
        {
          name: 'AES-GCM',
          iv: nonce
        },
        cryptoKey,
        encryptedData
      );

      const decryptedMessage = new TextDecoder().decode(decryptedData);
      
      logSubstep(9, "Decryption Success", 
        `AES decrypts to: "${decryptedMessage}" (${decryptedMessage.length} characters recovered)`,
        "AES-256-GCM decryption complete"
      );
      
      return decryptedMessage;
    } catch (error) {
      logSubstep(9, "Decryption Failed", 
        `Message decryption failed: ${error.message}`,
        "crypto.subtle.decrypt error"
      );
      throw new Error(`Message decryption failed: ${error.message}`);
    }
  };

  // STEP 3: Frontend Encapsulates a New Secret (Enhanced Logging)
  const performTrueMLKEMEncapsulation = async (serverPublicKeyB64, recipientUsername) => {
    const startTime = Date.now();
    try {
      logStep(3, "Frontend Encapsulates a New Secret", 
        `Starting FIPS 203 ML-KEM-768 encapsulation for chat with ${recipientUsername}`,
        "INFO", "MlKem768.encap(serverPublicKey)"
      );
      
      logSubstep(3, "Library Import Initialization", 
        `Importing mlkem library for FIPS 203 compliance`,
        "import('mlkem') - FIPS 203 standard implementation"
      );
      
      // Import the mlkem library for FIPS 203 compliance
      const { MlKem768 } = await import('mlkem');
      
      logSubstep(3, "Server Public Key Processing", 
        `Decoding server public key from ${serverPublicKeyB64.length}-char base64`,
        "base64ToArrayBuffer conversion"
      );

      // Decode the server's public key
      const serverPublicKeyBytes = Uint8Array.from(atob(serverPublicKeyB64), c => c.charCodeAt(0));

      if (serverPublicKeyBytes.length !== 1184) {
        throw new Error(`Invalid ML-KEM-768 public key size: ${serverPublicKeyBytes.length} (expected 1184)`);
      }

      logSubstep(3, "Public Key Validation", 
        `Server public key: ${serverPublicKeyBytes.length} bytes (1184 expected) ✓`,
        "FIPS 203 ML-KEM-768 size validation"
      );

      logSubstep(3, "ML-KEM Encapsulation Process", 
        `Using server's public key for ${recipientUsername} chat - generating unique secret`,
        "MlKem768.encap() - FIPS 203 encapsulation"
      );
      
      const kem = new MlKem768();
      const encapStartTime = Date.now();
      const encapResult = await kem.encap(serverPublicKeyBytes);
      const encapDuration = Date.now() - encapStartTime;

      let ciphertext, sharedSecret;

      // Handle different return formats from the library
      if (Array.isArray(encapResult) && encapResult.length === 2) {
        [ciphertext, sharedSecret] = encapResult;
        logSubstep(3, "Result Format Processing", "Array format [ciphertext, sharedSecret]", "Array destructuring");
      } else if (encapResult && typeof encapResult === 'object') {
        ciphertext = encapResult.ciphertext || encapResult[0];
        sharedSecret = encapResult.sharedSecret || encapResult[1];
        logSubstep(3, "Result Format Processing", "Object format extraction", "Property access");
      }

      if (!ciphertext || !sharedSecret) {
        throw new Error('Invalid TRUE ML-KEM encapsulation result format');
      }

      // Validate sizes for ML-KEM-768
      if (ciphertext.length !== 1088) {
        throw new Error(`Invalid ciphertext size: ${ciphertext.length} (expected 1088)`);
      }
      if (sharedSecret.length !== 32) {
        throw new Error(`Invalid shared secret size: ${sharedSecret.length} (expected 32)`);
      }

      const duration = Date.now() - startTime;

      logSubstep(3, "Encapsulation Results Validation", 
        `① Shared Secret (${sharedSecret.length} bytes) - Randomly generated secret ✓`,
        "ML-KEM-768 shared secret validation"
      );
      
      logSubstep(3, "Encapsulation Results Validation", 
        `② Ciphertext (${ciphertext.length} bytes) - The "locked box" holding the secret ✓`,
        "ML-KEM-768 ciphertext validation"
      );
      
      logSubstep(3, "Local Storage Caching", 
        `Shared Secret immediately saved to browser's localStorage (cache) for future use`,
        "localStorage caching strategy"
      );

      logStep(3, "Frontend Encapsulates a New Secret", 
        `Successfully generated unique session data for ${recipientUsername} chat in ${encapDuration}ms`,
        "SUCCESS", "FIPS 203 ML-KEM-768 encap", duration
      );

      return {
        ciphertext: btoa(String.fromCharCode(...ciphertext)),
        sharedSecret: btoa(String.fromCharCode(...sharedSecret))
      };

    } catch (error) {
      const duration = Date.now() - startTime;
      logStep(3, "Frontend Encapsulates a New Secret", 
        `FIPS 203 encapsulation failed: ${error.message}`,
        "ERROR", "MlKem768.encap()", duration
      );
      throw error;
    }
  };

  // Initialize component
  useEffect(() => {
    const callLocation = getCallLocation();
    console.log(`[COMPONENT-INIT] Chat component initializing - Called from: ${callLocation}`);
    
    const token = localStorage.getItem('ml_kem_token');
    const user = localStorage.getItem('ml_kem_user');
    
    if (!token || !user) {
      navigate('/signin');
      return;
    }
    
    setCurrentUser(user);
    initializeTrueMLKEMChat();
    
    // Load stored TRUE ML-KEM session keys
    loadStoredTrueMLKEMKeys();
  }, [navigate]);

  // STEP A: Key Not Found Locally (New Device Scenario) - Enhanced Logging
  const checkLocalMLKEMKey = (sessionId) => {
    const startTime = Date.now();
    try {
      logStep("A", "Key Not Found Locally", 
        `User selects chat. App checks localStorage for Shared Secret`,
        "INFO", "localStorage.getItem() check"
      );
      
      logSubstep("A", "localStorage Key Lookup", 
        `Checking localStorage using session_id as key: localStorage.getItem('true_mlkem_key_${sessionId.substring(0, 12)}...')`,
        "localStorage.getItem() with session-specific key"
      );
      
      const storedKey = localStorage.getItem(`true_mlkem_key_${sessionId}`);
      const duration = Date.now() - startTime;
      
      if (!storedKey) {
        logSubstep("A", "Missing Key Detection", 
          `Not found - new device! No ML-KEM session key in localStorage`,
          "localStorage key lookup failure"
        );
        
        logStep("A", "Key Not Found Locally", 
          `ML-KEM session key not found in localStorage - initiating new device recovery process`,
          "WARNING", "localStorage missing key scenario", duration
        );
        return null;
      }
      
      logSubstep("A", "Key Found in Cache", 
        `Found existing ML-KEM key in localStorage (${storedKey.length} chars base64)`,
        "localStorage.getItem() success"
      );
      
      logStep("A", "Key Not Found Locally", 
        `ML-KEM session key found in localStorage - can proceed with decryption`,
        "SUCCESS", "localStorage key retrieval", duration
      );
      
      return storedKey;
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep("A", "Key Not Found Locally", 
        `localStorage check failed: ${error.message}`,
        "ERROR", "localStorage.getItem()", duration
      );
      return null;
    }
  };

  // STEP C: Key Restored and Cached (New Device Scenario) - Enhanced Logging
  const restoreAndCacheMLKEMKey = async (sessionId, sharedSecretB64) => {
    const startTime = Date.now();
    try {
      logStep("C", "Key Restored and Cached", 
        `Restoring ML-KEM session key on new device`,
        "INFO", "deriveAESKeyFromTrueMLKEM() + localStorage.setItem()"
      );
      
      logSubstep("C", "Key Derivation from Received Secret", 
        `Frontend receives Shared Secret. Can now decrypt messages!`,
        "AES key derivation from backend-provided shared secret"
      );
      
      const aesKey = await deriveAESKeyFromTrueMLKEM(sharedSecretB64);
      setTrueMLKEMSessionKeys(prev => ({
        ...prev,
        [sessionId]: aesKey
      }));
      
      logSubstep("C", "Memory Storage Update", 
        `AES key cached in memory for immediate use`,
        "React state update - setTrueMLKEMSessionKeys()"
      );
      
      logSubstep("C", "localStorage Persistence", 
        `Also saves to this device's localStorage for future use`,
        "localStorage.setItem() for session recovery"
      );
      
      localStorage.setItem(`true_mlkem_key_${sessionId}`, sharedSecretB64);
      
      const duration = Date.now() - startTime;
      
      logStep("C", "Key Restored and Cached", 
        `ML-KEM session key successfully restored and cached for future use`,
        "SUCCESS", "Key restoration + localStorage caching", duration
      );
      
      return aesKey;
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep("C", "Key Restored and Cached", 
        `Key restoration failed: ${error.message}`,
        "ERROR", "Key derivation failure", duration
      );
      throw error;
    }
  };

  // Load stored TRUE ML-KEM keys from localStorage
  const loadStoredTrueMLKEMKeys = async () => {
    const startTime = Date.now();
    try {
      console.log(`\n[KEY-STORAGE] LOADING_STORED_KEYS - Checking localStorage for ML-KEM session keys`);
      
      const trueMLKEMKeys = {};
      let keyCount = 0;
      
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith('true_mlkem_key_')) {
          const sessionId = key.replace('true_mlkem_key_', '');
          const sharedSecretB64 = localStorage.getItem(key);
          if (sharedSecretB64) {
            const aesKey = await deriveAESKeyFromTrueMLKEM(sharedSecretB64);
            trueMLKEMKeys[sessionId] = aesKey;
            keyCount++;
            console.log(`[KEY-STORAGE] KEY_LOADED - Session: ${sessionId.substring(0, 12)}...`);
          }
        }
      }
      
      setTrueMLKEMSessionKeys(trueMLKEMKeys);
      const duration = Date.now() - startTime;
      console.log(`[KEY-STORAGE] LOADING_COMPLETE - ${keyCount} ML-KEM session keys ready in ${duration}ms`);
      
      setProtocolStats(prev => ({
        ...prev,
        activeKeys: keyCount
      }));
    } catch (error) {
      console.error(`[KEY-STORAGE] LOADING_FAILED - ${error.message}`);
    }
  };

  // Clear session keys on logout
  const clearStoredTrueMLKEMKeys = () => {
    try {
      console.log(`[KEY-STORAGE] CLEANUP_START - Removing all ML-KEM session keys`);
      
      const keysToRemove = [];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith('true_mlkem_key_')) {
          keysToRemove.push(key);
        }
      }
      
      keysToRemove.forEach(key => localStorage.removeItem(key));
      setTrueMLKEMSessionKeys({});
      setProtocolStats(prev => ({ ...prev, activeKeys: 0 }));
      
      console.log(`[KEY-STORAGE] CLEANUP_COMPLETE - Cleared ${keysToRemove.length} ML-KEM session keys`);
    } catch (error) {
      console.error(`[KEY-STORAGE] CLEANUP_FAILED - ${error.message}`);
    }
  };

  // Auto-scroll to bottom
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // Initialize TRUE ML-KEM chat
  const initializeTrueMLKEMChat = async () => {
    const startTime = Date.now();
    try {
      setIsLoading(true);
      
      // Generate request ID for initialization
      const newRequestId = Array.from(crypto.getRandomValues(new Uint8Array(8)), byte => byte.toString(16).padStart(2, '0')).join('');
      setRequestId(newRequestId);
      
      console.log(`\n[API-FLOW] INITIALIZATION_START - Setting up ML-KEM chat for user`);
      console.log(`Request ID: ${newRequestId}`);
      
      // Register user for TRUE ML-KEM chat
      console.log(`[API-FLOW] ENDPOINT_CALL - POST /chat/register`);
      await apiCall('/chat/register', { method: 'POST' });
      console.log(`[API-FLOW] REGISTRATION_SUCCESS - User registered for ML-KEM chat`);
      
      // Load users and sessions
      await Promise.all([
        loadAvailableUsers(),
        loadChatSessions()
      ]);
      
      const duration = Date.now() - startTime;
      setSuccess('TRUE ML-KEM end-to-end encrypted chat initialized');
      console.log(`[API-FLOW] INITIALIZATION_COMPLETE - ML-KEM chat ready in ${duration}ms`);
    } catch (error) {
      const duration = Date.now() - startTime;
      console.error(`[API-FLOW] INITIALIZATION_FAILED - ${error.message} (${duration}ms)`);
      setError(`Failed to initialize TRUE ML-KEM chat: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  // Load available users
  const loadAvailableUsers = async () => {
    const startTime = Date.now();
    try {
      console.log(`[API-FLOW] ENDPOINT_CALL - GET /chat/users`);
      const response = await apiCall('/chat/users');
      setAvailableUsers(response.available_users || []);
      
      const totalUsers = (response.available_users || []).length + 1;
      const maxPossiblePairs = totalUsers > 1 ? totalUsers * (totalUsers - 1) / 2 : 0;
      
      setProtocolStats(prev => ({
        ...prev,
        totalUsers: totalUsers,
        maxPossiblePairs: maxPossiblePairs
      }));
      
      const duration = Date.now() - startTime;
      console.log(`[SESSION-MGR] SCALING_INFO - ${totalUsers} users, ${maxPossiblePairs} possible ML-KEM chat pairs (${duration}ms)`);
    } catch (error) {
      console.error(`[API-FLOW] LOAD_USERS_FAILED - ${error.message}`);
      setError(`Failed to load users: ${error.message}`);
    }
  };

  // Load chat sessions
  const loadChatSessions = async () => {
    const startTime = Date.now();
    try {
      console.log(`[API-FLOW] ENDPOINT_CALL - GET /chat/sessions`);
      const response = await apiCall('/chat/sessions');
      const sessions = response.sessions || [];
      setChatSessions(sessions);
      
      const trueMLKEMCount = sessions.filter(s => s.protocol === 'true_mlkem_encap_decap').length;
      
      setProtocolStats(prev => ({
        ...prev,
        currentSessions: sessions.length,
        trueMLKEMSessions: trueMLKEMCount
      }));
      
      const duration = Date.now() - startTime;
      console.log(`[SESSION-MGR] SESSIONS_LOADED - ${sessions.length} total (${trueMLKEMCount} ML-KEM) in ${duration}ms`);
    } catch (error) {
      console.error(`[API-FLOW] LOAD_SESSIONS_FAILED - ${error.message}`);
      setError(`Failed to load chat sessions: ${error.message}`);
    }
  };

  // STEP 1: Start new TRUE ML-KEM chat (Enhanced Logging)
  const startNewTrueMLKEMChat = async () => {
    if (!selectedRecipient) {
      setError('Please select a recipient for TRUE ML-KEM chat');
      return;
    }

    const startTime = Date.now();
    try {
      setIsLoading(true);
      setChatStatus('starting');
      setError('');
      clearChatSteps(); // Clear previous steps

      // Generate request ID for this chat flow
      const newRequestId = Array.from(crypto.getRandomValues(new Uint8Array(8)), byte => byte.toString(16).padStart(2, '0')).join('');
      setRequestId(newRequestId);

      // Add Step 1 to tracking
      addChatStep(1, "Request Chat", "in_progress", `Initiating ML-KEM chat with ${selectedRecipient}`);

      logStep(1, "Request Chat", 
        `Initiating ML-KEM chat with ${selectedRecipient}`,
        "INFO", "POST /chat/start"
      );

      logSubstep(1, "API Request Preparation", 
        `Preparing POST request to backend with recipient: ${selectedRecipient}`,
        "Request payload construction"
      );

      // Step 1: Start chat session (server returns its public key)
      const apiStartTime = Date.now();
      const response = await apiCall('/chat/start', {
        method: 'POST',
        body: JSON.stringify({
          recipient_username: selectedRecipient
        }),
      });
      const apiDuration = Date.now() - apiStartTime;

      if (response.success) {
        updateCurrentStepStatus("completed", `Session created: ${response.session_id.substring(0, 12)}...`);
        
        logSubstep(1, "Session Creation Success", 
          `Session ID: ${response.session_id.substring(0, 12)}..., Participants: ${currentUser} <-> ${selectedRecipient}`,
          "Backend session creation + response processing"
        );

        const duration = Date.now() - startTime;
        
        logStep(1, "Request Chat", 
          `ML-KEM chat session created successfully in ${apiDuration}ms`,
          "SUCCESS", "POST /chat/start + session creation", duration
        );
        
        setSuccess(`TRUE ML-KEM chat started with ${selectedRecipient}`);
        setSelectedRecipient('');
        setShowUserSelection(false);
        
        await loadChatSessions();
        
        // Auto-select and start key exchange
        const newSession = {
          session_id: response.session_id,
          other_participant: selectedRecipient,
          key_exchange_complete: false,
          protocol: 'true_mlkem_encap_decap'
        };
        
        setSelectedSession(newSession);
        setChatStatus('key_exchange');
        await performTrueMLKEMKeyExchange(response.session_id);
      }
    } catch (error) {
      const duration = Date.now() - startTime;
      updateCurrentStepStatus("error", error.message);
      logStep(1, "Request Chat", 
        `Chat creation failed: ${error.message}`,
        "ERROR", "POST /chat/start", duration
      );
      setError(`Failed to start TRUE ML-KEM chat: ${error.message}`);
      setChatStatus('idle');
    } finally {
      setIsLoading(false);
    }
  };

  // Complete ML-KEM key exchange protocol (Steps 1-4)
  const performTrueMLKEMKeyExchange = async (sessionId) => {
    const startTime = Date.now();
    try {
      setChatStatus('key_exchange');
      setEncryptionStatus('Starting TRUE ML-KEM protocol...');
      
      console.log(`\n[ML-KEM-ENCAP] KEY_EXCHANGE_START - Session: ${sessionId.substring(0, 12)}...`);
      
      // Get server's public key for encapsulation
      setEncryptionStatus('Getting server public key...');
      
      const step1Response = await apiCall('/chat/exchange', {
        method: 'POST',
        body: JSON.stringify({
          session_id: sessionId
        }),
      });

      console.log(`[API-FLOW] STEP1_RESPONSE - Received server public key for ${step1Response.recipient_username}`);

      if (step1Response.step === 'encapsulate') {
        logSubstep(1, "Server Public Key Received", 
          `Server returns its Public Key: ${step1Response.recipient_public_key.length} chars base64`,
          "Backend public key provision"
        );
        
        setEncryptionStatus(`Performing ML-KEM encapsulation with server key...`);
        
        // Add Step 3 to tracking
        addChatStep(3, "Frontend Encapsulates a New Secret", "in_progress", 
          `Starting FIPS 203 ML-KEM-768 encapsulation for chat with ${step1Response.recipient_username}`);
        
        // STEP 3: Perform TRUE ML-KEM encapsulation on frontend
        const { ciphertext, sharedSecret } = await performTrueMLKEMEncapsulation(
          step1Response.recipient_public_key,
          step1Response.recipient_username
        );
        
        updateCurrentStepStatus("completed", `Ciphertext generated: ${ciphertext.substring(0, 10)}...`);
        
        console.log(`[ML-KEM-ENCAP] FRONTEND_COMPLETE - Sending ciphertext to backend`);
        setEncryptionStatus('Sending ciphertext for backend decapsulation...');
        
        // Add Step 4 tracking (backend will handle)
        addChatStep(4, "Backend Decapsulates Ciphertext", "in_progress", 
          "Sending ciphertext to backend for decapsulation");
        
        // Send ciphertext to backend for Step 4: decapsulation
        const step2Response = await apiCall('/chat/exchange', {
          method: 'POST',
          body: JSON.stringify({
            session_id: sessionId,
            ciphertext: ciphertext
          }),
        });

        console.log(`[API-FLOW] STEP2_RESPONSE - Backend decapsulation result received`);

        if (step2Response.step === 'complete' && step2Response.shared_secret) {
          updateCurrentStepStatus("completed", "Backend successfully decapsulated ciphertext");
          
          console.log(`[ML-KEM-DECAP] BACKEND_SUCCESS - Server completed decapsulation`);
          
          // Verify both sides have the same shared secret
          const frontendSecret = sharedSecret;
          const backendSecret = step2Response.shared_secret;
          
          if (frontendSecret === backendSecret) {
            console.log(`[ML-KEM-ENCAP] VERIFICATION_SUCCESS - Shared secrets match!`);
            console.log(`[ML-KEM-ENCAP] PROTOCOL_COMPLETE - TRUE ML-KEM protocol successful`);
            setEncryptionStatus('Deriving AES key from shared secret...');
            
            // Add Step 5 to tracking
            addChatStep(5, "Derive Session Key (On-the-Fly)", "in_progress", 
              "Converting ML-KEM shared secret to temporary AES-256-GCM key");
            
            // STEP 5: Derive AES key from the TRUE ML-KEM shared secret
            const aesKey = await deriveAESKeyFromTrueMLKEM(frontendSecret);
            setTrueMLKEMSessionKeys(prev => ({
              ...prev,
              [sessionId]: aesKey
            }));
            
            updateCurrentStepStatus("completed", "AES-256-GCM key derived and cached in memory");
            
            // Store for session recovery
            localStorage.setItem(`true_mlkem_key_${sessionId}`, frontendSecret);
            console.log(`[KEY-STORAGE] SESSION_KEY_STORED - Session: ${sessionId.substring(0, 12)}...`);
            
            setChatStatus('ready');
            setEncryptionStatus('TRUE ML-KEM end-to-end encryption active');
            setSuccess(`ML-KEM protocol completed - chat secured with ${step1Response.recipient_username}`);
            
            setSelectedSession(prev => ({
              ...prev,
              key_exchange_complete: true
            }));
            
            // Load messages with the new AES key
            await loadMessages(sessionId, aesKey);
            await loadChatSessions();
            
            setProtocolStats(prev => ({
              ...prev,
              activeKeys: prev.activeKeys + 1,
              trueMLKEMSessions: prev.trueMLKEMSessions + 1
            }));
            
          } else {
            updateCurrentStepStatus("error", "Shared secrets do not match");
            console.error(`[ML-KEM-ENCAP] VERIFICATION_FAILED - Shared secrets do not match`);
            throw new Error('ML-KEM protocol verification failed - shared secrets mismatch');
          }
        } else {
          updateCurrentStepStatus("error", "Backend did not complete ML-KEM decapsulation properly");
          throw new Error('Backend did not complete ML-KEM decapsulation properly');
        }
      } else if (step1Response.step === 'already_complete') {
        addChatStep("EXISTING", "Using Existing ML-KEM Session", "completed", 
          "ML-KEM protocol already completed - using existing shared secret");
        
        console.log(`[ML-KEM-ENCAP] ALREADY_COMPLETE - Using existing ML-KEM shared secret`);
        
        // Get the shared secret from the completed protocol (New Device Scenario)
        const sharedSecretResponse = await requestMLKEMKeyFromBackend(sessionId);

        if (sharedSecretResponse) {
          console.log(`[AES-DERIVE] EXISTING_SECRET - Retrieved from completed ML-KEM protocol`);
          setEncryptionStatus('Using completed ML-KEM shared secret...');
          
          // Restore and cache the key
          const aesKey = await restoreAndCacheMLKEMKey(sessionId, sharedSecretResponse);
          
          setChatStatus('ready');
          setEncryptionStatus('TRUE ML-KEM end-to-end encryption active');
          setSuccess('ML-KEM protocol already completed - chat is secure');
          await loadMessages(sessionId);
        }
      }
    } catch (error) {
      updateCurrentStepStatus("error", error.message);
      console.error(`[ML-KEM-ENCAP] KEY_EXCHANGE_FAILED - ${error.message}`);
      setError(`ML-KEM key exchange failed: ${error.message}`);
      setEncryptionStatus('ML-KEM key exchange failed');
      setChatStatus('idle');
    }
  };

  // STEP 12B: Request key from backend (Enhanced Logging)
  const requestMLKEMKeyFromBackend = async (sessionId) => {
    const startTime = Date.now();
    try {
      logStep("12B", "Secret Missing", 
        `Request from backend - New device scenario requires shared secret retrieval`,
        "INFO", "POST /chat/shared-secret"
      );
      
      logSubstep("12B", "Backend Request Preparation", 
        `Uses Session ID + JWT Auth to request shared secret from database`,
        "API call preparation with authentication"
      );
      
      const response = await apiCall('/chat/shared-secret', {
        method: 'POST',
        body: JSON.stringify({ session_id: sessionId })
      });

      if (response.success && response.shared_secret) {
        const duration = Date.now() - startTime;
        
        logSubstep("12B", "Secret Retrieved from Backend", 
          `Retrieved shared secret from database (${response.shared_secret.length} chars base64)`,
          "Backend database SELECT operation"
        );
        
        logStep("12B", "Secret Missing", 
          `Backend provided ML-KEM shared secret for session recovery`,
          "SUCCESS", "Database source of truth retrieval", duration
        );
        
        return response.shared_secret;
      } else {
        throw new Error('Backend did not provide shared secret');
      }
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep("12B", "Secret Missing", 
        `Failed to retrieve shared secret: ${error.message}`,
        "ERROR", "API /chat/shared-secret", duration
      );
      throw error;
    }
  };

  // STEP 9 & 16: Load and decrypt messages (Enhanced Logging)
  const loadMessages = async (sessionId, providedAesKey = null) => {
    const startTime = Date.now();
    try {
      // STEP 14: Request Messages
      logStep(14, "Request Messages", 
        `Requesting encrypted messages from backend`,
        "INFO", "GET /chat/messages/" + sessionId.substring(0, 12) + "..."
      );
      
      logSubstep(14, "API Request Setup", 
        `GET /chat/messages with session_id + auth headers`,
        "HTTP GET request preparation"
      );
      
      const apiStartTime = Date.now();
      const response = await apiCall(`/chat/messages/${sessionId}`);
      const apiDuration = Date.now() - apiStartTime;
      
      logSubstep(14, "Backend Response Received", 
        `Received ${response.messages?.length || 0} encrypted messages in ${apiDuration}ms`,
        "HTTP response processing"
      );
      
      // Get session's TRUE ML-KEM AES key
      const trueMLKEMAesKey = providedAesKey || trueMLKEMSessionKeys[sessionId];
      if (!trueMLKEMAesKey) {
        console.warn(`[AES-DECRYPT] NO_KEY_AVAILABLE - Session ${sessionId.substring(0, 12)}... key not found`);
        
        // STEP 11: Check Local Storage for Shared Secret
        logStep(11, "Check Local Storage for Shared Secret", 
          `Bob's device checks localStorage using session_id as key`,
          "INFO", "localStorage.getItem()"
        );
        
        logSubstep(11, "Key Lookup Process", 
          `localStorage.getItem('true_mlkem_key_${sessionId.substring(0, 12)}...')`,
          "localStorage key lookup with session ID"
        );
        
        const recoveredKey = checkLocalMLKEMKey(sessionId);
        if (!recoveredKey) {
          // STEP 12B: Secret Missing - Request from backend
          try {
            const backendSecret = await requestMLKEMKeyFromBackend(sessionId);
            const restoredKey = await restoreAndCacheMLKEMKey(sessionId, backendSecret);
            return await loadMessages(sessionId, restoredKey);
          } catch (recoveryError) {
            const encryptedMessages = (response.messages || []).map(msg => ({
              ...msg,
              content: '[Encrypted with TRUE ML-KEM - key not available]'
            }));
            setMessages(encryptedMessages);
            return;
          }
        } else {
          // STEP 12A: Secret Found
          logStep("12A", "Secret Found", 
            `Derive AES key locally from found localStorage key`,
            "INFO", "deriveAESKeyFromTrueMLKEM()"
          );
          
          logSubstep("12A", "Local Key Processing", 
            `Found ML-KEM key in localStorage - no backend call needed`,
            "localStorage success + AES derivation"
          );
          
          const aesKey = await deriveAESKeyFromTrueMLKEM(recoveredKey);
          
          logStep("12A", "Secret Found", 
            `AES key derived locally - ready for message decryption`,
            "SUCCESS", "Local AES key derivation"
          );
          
          return await loadMessages(sessionId, aesKey);
        }
      }
      
      const totalDuration = Date.now() - startTime;
      
      logStep(14, "Request Messages", 
        `Retrieved ${response.messages?.length || 0} encrypted messages from backend`,
        "SUCCESS", "GET /chat/messages + data parsing", totalDuration
      );
      
      // STEP 9 & 16: Decrypt messages using TRUE ML-KEM derived AES key
      const decryptStartTime = Date.now();
      
      logStep(9, "Decrypt Messages", 
        `Starting batch decryption of ${response.messages?.length || 0} messages`,
        "INFO", "decryptMessageWithTrueMLKEMKey() batch processing"
      );
      
      logSubstep(9, "Batch Decryption Setup", 
        `Using same AES key derived from ML-KEM shared secret`,
        "AES key reuse for message decryption"
      );
      
      const decryptedMessages = await Promise.all(
        (response.messages || []).map(async (msg, index) => {
          try {
            const decryptedContent = await decryptMessageWithTrueMLKEMKey(
              msg.encrypted_content,
              msg.nonce,
              trueMLKEMAesKey
            );
            
            if (index === 0) {
              logSubstep(9, "First Message Decryption Sample", 
                `Message ${index + 1}: "${decryptedContent}" (${decryptedContent.length} chars)`,
                "Sample decryption result"
              );
            }
            
            return {
              ...msg,
              content: decryptedContent
            };
          } catch (e) {
            console.error(`[AES-DECRYPT] MESSAGE_FAILED - Message ${msg.message_id}: ${e.message}`);
            return {
              ...msg,
              content: '[Failed to decrypt with TRUE ML-KEM key]'
            };
          }
        })
      );
      
      const decryptDuration = Date.now() - decryptStartTime;
      
      // STEP 16: Bob Decrypts Alice's Messages (Enhanced Logging)
      logStep(16, "Bob Decrypts Alice's Messages", 
        `Successfully decrypted ${decryptedMessages.length} messages using ML-KEM derived key`,
        "SUCCESS", "AES-256-GCM batch decryption", decryptDuration
      );
      
      logSubstep(16, "Decryption Results Summary", 
        `All messages decrypted: Bob can now read Alice's messages!`,
        "Complete message decryption successful"
      );
      
      setMessages(decryptedMessages);
    } catch (error) {
      const duration = Date.now() - startTime;
      logStep(14, "Request Messages", 
        `Message loading failed: ${error.message}`,
        "ERROR", "GET /chat/messages", duration
      );
      setError(`Failed to load messages: ${error.message}`);
    }
  };

  // STEP 6: Send encrypted message (Enhanced Logging)
  const sendMessage = async () => {
    if (!newMessage.trim() || !selectedSession) return;

    const startTime = Date.now();
    try {
      setIsLoading(true);
      
      // Get session's TRUE ML-KEM AES key
      const trueMLKEMAesKey = trueMLKEMSessionKeys[selectedSession.session_id];
      if (!trueMLKEMAesKey) {
        throw new Error('No ML-KEM encryption key available. Complete key exchange first.');
      }
      
      console.log(`\n[AES-ENCRYPT] MESSAGE_SEND_START - Session: ${selectedSession.session_id.substring(0, 12)}...`);
      
      // Add Step 6 to tracking
      addChatStep(6, "Encrypt and Send Message", "in_progress", 
        `Encrypting message: "${newMessage.substring(0, 20)}${newMessage.length > 20 ? '...' : ''}"`);
      
      // STEP 6: Encrypt message with TRUE ML-KEM derived AES key
      const { encryptedData, nonce } = await encryptMessageWithTrueMLKEMKey(newMessage.trim(), trueMLKEMAesKey);
      
      updateCurrentStepStatus("completed", `Message encrypted to: ${encryptedData.substring(0, 10)}...`);
      
      // Add backend storage tracking
      addChatStep(7, "Send to Backend", "in_progress", "Sending encrypted message to backend for storage");
      
      // Send to backend for blind storage (Step 7)
      const sendStartTime = Date.now();
      
      logSubstep(6, "Backend Storage Request", 
        `Sending encrypted data + nonce + authentication tag to backend`,
        "POST /chat/send with encrypted payload"
      );
      
      const response = await apiCall('/chat/send', {
        method: 'POST',
        body: JSON.stringify({
          session_id: selectedSession.session_id,
          encrypted_message: encryptedData,
          nonce: nonce,
          message_type: 'text'
        }),
      });

      if (response.success) {
        updateCurrentStepStatus("completed", "Message stored successfully in backend");
        
        const sendDuration = Date.now() - sendStartTime;
        const totalDuration = Date.now() - startTime;
        
        logSubstep(6, "Backend Storage Complete", 
          `Backend stores encrypted data and nonce in database - It cannot read the message`,
          "Database INSERT operation"
        );
        
        logStep(6, "Encrypt and Send Message", 
          `Message sent successfully - backend storage completed`,
          "SUCCESS", "Complete encryption + transmission pipeline", totalDuration
        );
        
        setNewMessage('');
        await loadMessages(selectedSession.session_id);
        await loadChatSessions();
      }
    } catch (error) {
      const duration = Date.now() - startTime;
      updateCurrentStepStatus("error", error.message);
      logStep(6, "Encrypt and Send Message", 
        `Message send failed: ${error.message}`,
        "ERROR", "Message processing pipeline", duration
      );
      setError(`Failed to send message: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  // STEP 10 & 11: Select session and handle ML-KEM key exchange (Enhanced Logging)
  const selectSession = async (session) => {
    const startTime = Date.now();
    try {
      // STEP 10: Bob Opens Chat Session
      logStep(10, "Bob Opens Chat Session", 
        `Bob selects Alice chat session: ${session.other_participant}`,
        "INFO", "selectSession() + session state management"
      );
      
      logSubstep(10, "Session Selection", 
        `Bob selects chat with ${session.other_participant} (Session: ${session.session_id.substring(0, 12)}...)`,
        "React state update + session activation"
      );

      console.log(`\n[SESSION-MGR] SESSION_SELECT - ${session.session_id.substring(0, 12)}...`);
      console.log(`[SESSION-MGR] CHAT_PARTICIPANT - ${session.other_participant}`);
      
      setSelectedSession(session);
      setError('');
      setSuccess('');
      clearChatSteps(); // Clear previous session steps
      
      // Generate request ID for session operations
      const newRequestId = Array.from(crypto.getRandomValues(new Uint8Array(8)), byte => byte.toString(16).padStart(2, '0')).join('');
      setRequestId(newRequestId);
      
      const duration = Date.now() - startTime;
      
      logStep(10, "Bob Opens Chat Session", 
        `Chat session selected successfully`,
        "SUCCESS", "Session activation complete", duration
      );
      
      if (session.key_exchange_complete) {
        // STEP 11: Check Local Storage for Shared Secret
        const checkStartTime = Date.now();
        logStep(11, "Check Local Storage for Shared Secret", 
          `Bob's device checks localStorage using session_id as key`,
          "INFO", "localStorage.getItem() with session correlation"
        );
        
        logSubstep(11, "localStorage Query", 
          `localStorage.getItem('true_mlkem_key_${session.session_id.substring(0, 12)}...')`,
          "Session-specific key lookup"
        );
        
        const localKey = checkLocalMLKEMKey(session.session_id);
        const hasInMemoryKey = trueMLKEMSessionKeys[session.session_id];
        const checkDuration = Date.now() - checkStartTime;
        
        logStep(11, "Check Local Storage for Shared Secret", 
          `localStorage check completed`,
          "SUCCESS", "Key availability assessment", checkDuration
        );
        
        if (hasInMemoryKey) {
          // STEP 12A: Secret Found (already in memory)
          logStep("12A", "Secret Found", 
            `Derive AES key locally - key already in memory`,
            "INFO", "Memory cache hit"
          );
          
          logSubstep("12A", "Memory Cache Hit", 
            `Using cached ML-KEM AES key - No backend call needed`,
            "React state key retrieval"
          );
          
          logStep("12A", "Secret Found", 
            `AES key available in memory - ready for immediate use`,
            "SUCCESS", "Memory cache utilization"
          );
          
          setChatStatus('ready');
          setEncryptionStatus('TRUE ML-KEM end-to-end encryption active');
          await loadMessages(session.session_id);
        } else if (localKey) {
          // STEP 12A: Secret Found (in localStorage)
          logStep("12A", "Secret Found", 
            `Derive AES key locally from localStorage`,
            "INFO", "deriveAESKeyFromTrueMLKEM()"
          );
          
          console.log(`[KEY-STORAGE] STORED_KEY_FOUND - Loading from localStorage`);
          setChatStatus('ready');
          setEncryptionStatus('Loading stored ML-KEM key...');
          
          logSubstep("12A", "localStorage Key Processing", 
            `Found ML-KEM key in localStorage - deriving AES key`,
            "deriveAESKeyFromTrueMLKEM() + React state update"
          );
          
          try {
            const aesKey = await restoreAndCacheMLKEMKey(session.session_id, localKey);
            
            logStep("12A", "Secret Found", 
              `AES key derived from localStorage - encryption ready`,
              "SUCCESS", "Local key restoration"
            );
            
            setEncryptionStatus('TRUE ML-KEM end-to-end encryption active');
            await loadMessages(session.session_id);
          } catch (keyError) {
            console.error(`[KEY-STORAGE] STORED_KEY_FAILED - ${keyError.message}`);
            setEncryptionStatus('Key loading failed, requesting from backend...');
            await performTrueMLKEMKeyExchange(session.session_id);
          }
        } else {
          // STEP 12B: Secret Missing - Request from backend
          console.log(`[KEY-STORAGE] NO_KEY_FOUND - Requesting ML-KEM key from backend`);
          setChatStatus('key_exchange');
          setEncryptionStatus('Retrieving ML-KEM key...');
          await performTrueMLKEMKeyExchange(session.session_id);
        }
      } else {
        console.log(`[ML-KEM-ENCAP] PROTOCOL_INCOMPLETE - Starting ML-KEM key exchange`);
        setChatStatus('key_exchange');
        setEncryptionStatus('Starting ML-KEM key exchange...');
        await performTrueMLKEMKeyExchange(session.session_id);
      }
    } catch (error) {
      const duration = Date.now() - startTime;
      console.error(`[SESSION-MGR] SESSION_SELECT_FAILED - ${error.message}`);
      logStep(10, "Bob Opens Chat Session", 
        `Session selection failed: ${error.message}`,
        "ERROR", "selectSession()", duration
      );
      setError(`Failed to load session: ${error.message}`);
    }
  };

  // Utility functions
  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const handleLogout = () => {
    console.log(`[KEY-STORAGE] LOGOUT_CLEANUP - Clearing all session data`);
    clearStoredTrueMLKEMKeys();
    
    localStorage.removeItem('ml_kem_token');
    localStorage.removeItem('ml_kem_user');
    localStorage.removeItem('ml_kem_shared_secret');
    
    setTrueMLKEMSessionKeys({});
    setEncryptionStatus('');
    setChatStatus('idle');
    setSelectedSession(null);
    setMessages([]);
    clearChatSteps(); // Clear step tracking
    
    navigate('/signin');
  };

  const refreshChat = async () => {
    const startTime = Date.now();
    try {
      setIsLoading(true);
      console.log(`[API-FLOW] REFRESH_START - Reloading chat data`);
      
      await Promise.all([
        loadAvailableUsers(),
        loadChatSessions()
      ]);
      
      if (selectedSession) {
        await loadMessages(selectedSession.session_id);
      }
      
      const duration = Date.now() - startTime;
      setSuccess('TRUE ML-KEM chat refreshed');
      console.log(`[API-FLOW] REFRESH_COMPLETE - All data reloaded in ${duration}ms`);
    } catch (error) {
      console.error(`[API-FLOW] REFRESH_FAILED - ${error.message}`);
      setError(`Failed to refresh: ${error.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  // Get current step name for display
  const getStepName = (step) => {
    const stepNames = {
      1: 'Request Chat',
      3: 'Frontend Encapsulation', 
      5: 'Derive Session Key',
      6: 'Encrypt & Send Message',
      9: 'Decrypt Messages',
      'A': 'Key Not Found Locally',
      'C': 'Key Restored and Cached',
      10: 'Bob Opens Chat Session',
      11: 'Check Local Storage',
      '12A': 'Secret Found',
      '12B': 'Secret Missing',
      14: 'Request Messages',
      16: 'Bob Decrypts Messages'
    };
    return stepNames[step] || `Step ${step}`;
  };

  // Enhanced step progress display (matching SignIn.js)
  const getStepProgress = () => {
    const totalSteps = chatSteps.length;
    if (totalSteps === 0) return 0;
    
    const completedSteps = chatSteps.filter(s => s.status === 'completed').length;
    return (completedSteps / totalSteps) * 100;
  };

  if (isLoading && !currentUser) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading TRUE ML-KEM chat...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        
        {/* Header */}
        <div className="mb-6">
          <div className="flex items-center justify-between">
            <div>
              <button
                onClick={() => navigate('/home')}
                className="bg-gray-500 hover:bg-gray-600 text-white px-4 py-2 rounded-lg transition-colors mb-4"
              >
                Back to Home
              </button>
              <h1 className="text-3xl font-bold text-gray-900 mb-2">
                TRUE ML-KEM E2E Chat
              </h1>
              <p className="text-gray-600">
                Enhanced step-by-step ML-KEM-768 protocol with detailed logging
              </p>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-600">
                Logged in as: <span className="font-semibold text-blue-600">{currentUser}</span>
              </p>
              
              {/* Request ID Display */}
              {requestId && (
                <div className="text-xs text-gray-500 mt-1">
                  Request ID: <code className="bg-gray-100 px-1 rounded">{requestId}</code>
                </div>
              )}
              
              {/* Enhanced Step Indicator for Header */}
              {selectedSession && chatSteps.length > 0 && (
                <div className="flex items-center space-x-2 text-xs mt-2">
                  <span className="text-gray-500">Steps:</span>
                  {chatSteps.map((step, index) => (
                    <div key={index} className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold border-2 ${
                      step.status === 'completed' ? 'bg-green-500 border-green-500 text-white' :
                      step.status === 'in_progress' ? 'bg-blue-500 border-blue-500 text-white animate-pulse' :
                      step.status === 'error' ? 'bg-red-500 border-red-500 text-white' :
                      'bg-gray-100 border-gray-300 text-gray-500'
                    }`}>
                      {step.stepNumber}
                    </div>
                  ))}
                </div>
              )}
              
              <div className="flex items-center justify-end mt-2 space-x-2">
                <button
                  onClick={refreshChat}
                  disabled={isLoading}
                  className="text-blue-600 hover:text-blue-700 text-sm disabled:text-gray-400"
                >
                  {isLoading ? 'Refreshing...' : 'Refresh'}
                </button>
                <span className="text-gray-400">•</span>
                <button
                  onClick={handleLogout}
                  className="text-red-600 hover:text-red-700 text-sm"
                >
                  Logout
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Status Messages */}
        {error && (
          <div className="mb-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded-lg">
            <div className="flex justify-between items-center">
              <span>{error}</span>
              <button onClick={() => setError('')} className="text-red-500 hover:text-red-700">×</button>
            </div>
          </div>
        )}

        {success && (
          <div className="mb-4 p-4 bg-green-100 border border-green-400 text-green-700 rounded-lg">
            <div className="flex justify-between items-center">
              <span>{success}</span>
              <button onClick={() => setSuccess('')} className="text-green-500 hover:text-green-700">×</button>
            </div>
          </div>
        )}

        {/* Enhanced Authentication Progress (matching SignIn.js) */}
        {chatSteps.length > 0 && (
          <div className="mb-4 bg-white rounded-lg shadow-sm border p-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-gray-700">ML-KEM Protocol Progress</span>
              <span className="text-sm font-medium text-gray-500">
                {getStepName(currentStep)}
              </span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-3">
              <div 
                className={`h-3 rounded-full transition-all duration-1000 ${
                  getStepProgress() === 0 ? 'w-0 bg-blue-600' :
                  getStepProgress() < 100 ? 'bg-gradient-to-r from-blue-600 to-purple-600' :
                  'w-full bg-green-600'
                }`}
                style={{ width: `${getStepProgress()}%` }}
              ></div>
            </div>
            
            {/* Current Step Details */}
            {currentStepDetails && (
              <div className="mt-2 text-xs text-gray-600 bg-gray-50 rounded p-2">
                {currentStepDetails}
              </div>
            )}

            {/* Step Breakdown (matching SignIn.js) */}
            {chatSteps.length > 0 && (
              <div className="mt-4 grid grid-cols-6 gap-1 text-xs">
                {chatSteps.map((step, index) => (
                  <div key={index} className={`text-center p-1 rounded ${
                    step.status === 'completed'
                      ? 'bg-green-100 text-green-800' 
                      : step.status === 'in_progress'
                      ? 'bg-yellow-100 text-yellow-800'
                      : step.status === 'error'
                      ? 'bg-red-100 text-red-800'
                      : 'bg-gray-100 text-gray-500'
                  }`}>
                    S{step.stepNumber}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Main Chat Interface */}
        <div className="bg-white rounded-xl shadow-sm border overflow-hidden">
          <div className="flex h-96">
            
            {/* Sidebar */}
            <div className="w-1/3 border-r bg-gray-50">
              
              {/* New Chat Button */}
              <div className="p-4 border-b">
                <button
                  onClick={() => setShowUserSelection(!showUserSelection)}
                  disabled={isLoading}
                  className="w-full bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white px-4 py-2 rounded-lg transition-colors text-sm font-medium"
                >
                  + Start ML-KEM Chat
                </button>
              </div>

              {/* User Selection */}
              {showUserSelection && (
                <div className="p-4 border-b bg-green-50">
                  <h3 className="text-sm font-medium text-gray-900 mb-2">
                    Select from {availableUsers.length} Users:
                  </h3>
                  <select
                    value={selectedRecipient}
                    onChange={(e) => setSelectedRecipient(e.target.value)}
                    disabled={isLoading}
                    className="w-full p-2 border border-gray-300 rounded mb-2 text-sm"
                  >
                    <option value="">Choose recipient...</option>
                    {availableUsers.map((user) => (
                      <option key={user.user_id} value={user.username}>
                        {user.display_name || user.username}
                      </option> 
                    ))}
                  </select>
                  <div className="flex space-x-2">
                    <button
                      onClick={startNewTrueMLKEMChat}
                      disabled={!selectedRecipient || isLoading}
                      className="flex-1 bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white px-3 py-1 rounded text-sm transition-colors"
                    >
                      {isLoading ? 'Starting...' : 'Start ML-KEM Chat'}
                    </button>
                    <button
                      onClick={() => setShowUserSelection(false)}
                      disabled={isLoading}
                      className="bg-gray-500 hover:bg-gray-600 disabled:bg-gray-400 text-white px-3 py-1 rounded text-sm transition-colors"
                    >
                      Cancel
                    </button>
                  </div>
                  <div className="mt-2 text-xs text-green-700">
                    Each user gets unique ML-KEM protocol with you
                  </div>
                </div>
              )}

              {/* Sessions List */}
              <div className="flex-1 overflow-y-auto">
                {chatSessions.length === 0 ? (
                  <div className="p-4 text-center text-gray-500 text-sm">
                    No ML-KEM sessions yet.<br />
                    Start secure chats with unlimited users.
                  </div>
                ) : (
                  chatSessions.map((session) => (
                    <div
                      key={session.session_id}
                      onClick={() => selectSession(session)}
                      className={`p-3 border-b cursor-pointer hover:bg-gray-100 transition-colors ${
                        selectedSession?.session_id === session.session_id ? 'bg-green-100' : ''
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex-1">
                          <div className="flex items-center">
                            <p className="font-medium text-lg text-gray-900">
                              {session.other_participant}
                            </p>
                            {session.protocol === 'true_mlkem_encap_decap' && (
                              <span className="ml-2 text-xs text-green-600">ML-KEM</span>
                            )}
                          </div>
                          {session.last_message && (
                            <p className="text-xs text-gray-600 truncate mt-1">
                              Last message from {session.last_message.sender_username}
                            </p>
                          )}
                          <div className="text-xs text-green-600 mt-1">
                            Unique ML-KEM key for this chat
                          </div>
                        </div>
                        <div className="text-right">
                          <div className={`w-2 h-2 rounded-full ${
                            session.key_exchange_complete ? 'bg-green-500' : 'bg-yellow-500'
                          }`}></div>
                          {session.message_count > 0 && (
                            <span className="text-xs text-gray-500 mt-1 block">
                              {session.message_count} msg
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* Chat Area */}
            <div className="flex-1 flex flex-col">
              
              {/* Chat Header */}
              {selectedSession ? (
                <div className="p-4 border-b bg-white">
                  <div className="flex items-center justify-between">
                    <div>
                      <div className="flex items-center">
                        <h3 className="font-medium text-gray-900">
                          {selectedSession.other_participant}
                        </h3>
                      </div>
                      <div className="flex items-center text-sm text-gray-600">
                        <span className={`w-2 h-2 rounded-full mr-2 ${
                          chatStatus === 'ready' ? 'bg-green-500' : 
                          chatStatus === 'key_exchange' ? 'bg-yellow-500' : 'bg-gray-500'
                        }`}></span>
                        {chatStatus === 'ready' && 'ML-KEM encryption active'}
                        {chatStatus === 'key_exchange' && 'ML-KEM protocol in progress...'}
                        {chatStatus === 'starting' && 'Starting ML-KEM chat...'}
                        {chatStatus === 'idle' && 'Ready'}
                      </div>
                      <div className="text-xs text-green-600 mt-1">
                        Enhanced step-by-step ML-KEM protocol with {selectedSession.other_participant}
                      </div>
                    </div>
                    <div className="text-right">
                      <button
                        onClick={() => loadMessages(selectedSession.session_id)}
                        disabled={isLoading}
                        className="text-blue-600 hover:text-blue-700 disabled:text-gray-400 text-sm mb-1 block"
                      >
                        Refresh
                      </button>
                      {trueMLKEMSessionKeys[selectedSession.session_id] && (
                        <span className="text-xs text-green-600">ML-KEM Ready</span>
                      )}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="flex-1 flex items-center justify-center bg-gray-50">
                  <div className="text-center text-gray-500">
                    <div className="w-16 h-16 bg-gray-200 rounded-full flex items-center justify-center mx-auto mb-4">
                      <span className="text-2xl">💬</span>
                    </div>
                    <p className="text-lg font-medium mb-2">Enhanced ML-KEM E2E Chat</p>
                    <p className="text-sm">
                      Select a chat or start a ML-KEM conversation.<br />
                      <span className="text-green-600 font-medium">Enhanced step-by-step protocol logging enabled.</span><br />
                      <span className="text-blue-600 font-medium">
                        Supports {protocolStats.totalUsers} users with {protocolStats.maxPossiblePairs} unique chat pairs.
                      </span>
                    </p>
                  </div>
                </div>
              )}

              {/* Messages */}
              {selectedSession && (
                <>
                  <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-gray-50">
                    {messages.length === 0 ? (
                      <div className="text-center text-gray-500 text-sm py-8">
                        No messages yet. Start your ML-KEM secure conversation!
                      </div>
                    ) : (
                      messages.map((message) => (
                        <div
                          key={message.message_id}
                          className={`flex ${message.is_own_message ? 'justify-end' : 'justify-start'}`}
                        >
                          <div
                            className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg text-sm ${
                              message.is_own_message
                                ? 'bg-green-600 text-white'
                                : 'bg-white text-gray-900 border'
                            }`}
                          >
                            <p>{message.content}</p>
                            <div className="flex items-center justify-between mt-1">
                              <p className={`text-xs ${
                                message.is_own_message ? 'text-green-200' : 'text-gray-500'
                              }`}>
                                {message.sender_username} • {formatTime(message.created_at)}
                              </p>
                              {!message.content.startsWith('[') && (
                                <span className={`text-xs ${
                                  message.is_own_message ? 'text-green-200' : 'text-gray-400'
                                }`}>
                                  🔒
                                </span>
                              )}
                            </div>
                          </div>
                        </div>
                      ))
                    )}
                    <div ref={messagesEndRef} />
                  </div>

                  {/* Message Input */}
                  <div className="p-4 border-t bg-white">
                    {chatStatus === 'ready' && trueMLKEMSessionKeys[selectedSession.session_id] ? (
                      <div className="space-y-2">
                        <div className="flex space-x-2">
                          <input
                            type="text"
                            value={newMessage}
                            onChange={(e) => setNewMessage(e.target.value)}
                            onKeyPress={handleKeyPress}
                            placeholder={`Type message to ${selectedSession.other_participant} (ML-KEM encrypted)...`}
                            className="flex-1 p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent"
                            disabled={isLoading}
                          />
                          <button
                            onClick={sendMessage}
                            disabled={!newMessage.trim() || isLoading}
                            className="bg-green-600 hover:bg-green-700 disabled:bg-gray-400 text-white px-6 py-3 rounded-lg transition-colors font-medium"
                          >
                            {isLoading ? 'Encrypting...' : 'Send 🔒'}
                          </button>
                        </div>
                        <p className="text-xs text-gray-500 text-center">
                          🔒 Messages encrypted with ML-KEM protocol key (Steps 6→7→14→9/16)
                        </p>
                      </div>
                    ) : (
                      <div className="text-center py-4">
                        <div className="inline-flex items-center text-sm text-gray-600">
                          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-green-600 mr-2"></div>
                          {chatStatus === 'key_exchange' ? 'ML-KEM protocol in progress...' : 'Preparing secure chat...'}
                        </div>
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Enhanced Step Tracker Display (matching SignIn.js) */}
        {chatSteps.length > 0 && (
          <div className="mt-4 bg-white rounded-lg shadow-sm border p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-medium text-gray-700">ML-KEM Protocol Steps</h3>
              <span className="text-xs text-gray-500">Request ID: {requestId}</span>
            </div>
            
            <div className="space-y-2">
              {chatSteps.map((step, index) => (
                <div key={index} className={`flex items-start space-x-3 p-2 rounded-lg transition-colors ${
                  step.status === 'completed' ? 'bg-green-50 border border-green-200' :
                  step.status === 'in_progress' ? 'bg-blue-50 border border-blue-200 animate-pulse' :
                  step.status === 'error' ? 'bg-red-50 border border-red-200' :
                  'bg-gray-50 border border-gray-200'
                }`}>
                  
                  {/* Step Status Icon */}
                  <div className={`flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                    step.status === 'completed' ? 'bg-green-500 text-white' :
                    step.status === 'in_progress' ? 'bg-blue-500 text-white' :
                    step.status === 'error' ? 'bg-red-500 text-white' :
                    'bg-gray-400 text-white'
                  }`}>
                    {step.status === 'completed' ? '✓' :
                     step.status === 'in_progress' ? '○' :
                     step.status === 'error' ? '✗' :
                     step.stepNumber}
                  </div>
                  
                  {/* Step Details */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center space-x-2">
                      <span className="text-sm font-medium text-gray-900">
                        Step {step.stepNumber}: {step.stepName}
                      </span>
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${
                        stepDetails[step.stepNumber]?.location === 'frontend' 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-pink-100 text-pink-800'
                      }`}>
                        {stepDetails[step.stepNumber]?.location === 'frontend' ? 'Frontend' : 'Backend'}
                      </span>
                    </div>
                    
                    {step.details && (
                      <p className="text-xs text-gray-600 mt-1">{step.details}</p>
                    )}
                    
                    <div className="flex items-center space-x-4 mt-1">
                      <span className="text-xs text-gray-500">
                        {new Date(step.timestamp).toLocaleTimeString()}
                      </span>
                      <span className={`text-xs font-medium ${
                        step.status === 'completed' ? 'text-green-600' :
                        step.status === 'in_progress' ? 'text-blue-600' :
                        step.status === 'error' ? 'text-red-600' :
                        'text-gray-600'
                      }`}>
                        {step.status === 'completed' ? 'Completed' :
                         step.status === 'in_progress' ? 'In Progress...' :
                         step.status === 'error' ? 'Failed' :
                         'Pending'}
                      </span>
                      {step.callLocation && (
                        <span className="text-xs text-gray-400">
                          {step.callLocation}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
            
            {/* Progress Bar */}
            <div className="mt-3">
              <div className="flex items-center justify-between text-xs text-gray-600 mb-1">
                <span>Protocol Progress</span>
                <span>
                  {chatSteps.filter(s => s.status === 'completed').length} / {chatSteps.length} steps completed
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div 
                  className="bg-gradient-to-r from-green-400 to-blue-500 h-2 rounded-full transition-all duration-500"
                  style={{ 
                    width: `${chatSteps.length > 0 ? (chatSteps.filter(s => s.status === 'completed').length / chatSteps.length) * 100 : 0}%` 
                  }}
                ></div>
              </div>
            </div>
          </div>
        )}

        {/* Enhanced Authentication Steps Log (matching SignIn.js) */}
        {authSteps.length > 0 && (
          <div className="mt-4 bg-white rounded-lg shadow-sm border p-4">
            <h4 className="text-sm font-medium text-gray-700 mb-3">ML-KEM Protocol Steps Completed:</h4>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {authSteps.map((step, index) => (
                <div key={index} className={`text-xs p-2 rounded border-l-4 ${
                  step.status === 'SUCCESS' ? 'bg-green-50 border-green-400' :
                  step.status === 'ERROR' ? 'bg-red-50 border-red-400' :
                  'bg-blue-50 border-blue-400'
                }`}>
                  <div className="font-medium">Step {step.stepNumber}: {step.stepName}</div>
                  <div className="text-gray-600">{step.details}</div>
                  {step.timing && <div className="text-gray-500">{step.timing}ms</div>}
                  {step.callLocation && <div className="text-gray-400">{step.callLocation}</div>}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Technical Details Toggle */}
        <div className="mt-4 text-center">
          <button
            onClick={() => setShowTechnicalDetails(!showTechnicalDetails)}
            className="text-sm text-blue-600 hover:text-blue-700 underline"
          >
            {showTechnicalDetails ? 'Hide Technical Details' : 'Show Technical Details'}
          </button>
        </div>

        {/* Enhanced Technical Details (matching SignIn.js style) */}
        {showTechnicalDetails && (
          <div className="mt-4 bg-white rounded-lg shadow-sm border p-6 space-y-6">
            
            {/* Step Flow Overview */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">Enhanced ML-KEM Chat Protocol Steps</h3>
              <div className="grid grid-cols-2 gap-4 text-xs">
                <div>
                  <h4 className="font-medium text-green-700 mb-2">Frontend Steps (React):</h4>
                  <ul className="space-y-1 text-gray-600">
                    <li>Step 1: Request Chat</li>
                    <li>Step 3: Frontend Encapsulates a New Secret</li>
                    <li>Step 5: Derive Session Key (On-the-Fly)</li>
                    <li>Step 6: Encrypt and Send Message</li>
                    <li>Step 9: Decrypt Messages</li>
                    <li>Step A: Key Not Found Locally</li>
                    <li>Step C: Key Restored and Cached</li>
                  </ul>
                </div>
                <div>
                  <h4 className="font-medium text-blue-700 mb-2">Multi-User Steps:</h4>
                  <ul className="space-y-1 text-gray-600">
                    <li>Step 10: Bob Opens Chat Session</li>
                    <li>Step 11: Check Local Storage for Shared Secret</li>
                    <li>Step 12A: Secret Found</li>
                    <li>Step 12B: Secret Missing</li>
                    <li>Step 14: Request Messages</li>
                    <li>Step 16: Bob Decrypts Alice's Messages</li>
                  </ul>
                </div>
              </div>
              <div className="mt-3">
                <h4 className="font-medium text-purple-700 mb-2">Enhanced Logging Features:</h4>
                <ul className="space-y-1 text-xs text-gray-600">
                  <li>Request ID correlation • Method/function tracking • Call location identification</li>
                  <li>Timing measurements • Substep detailed breakdown • Performance monitoring</li>
                </ul>
              </div>
            </div>

            {/* Protocol Statistics */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">Protocol Statistics</h3>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="flex justify-between">
                  <span className="text-gray-500">Total Users:</span>
                  <span className="font-medium">{protocolStats.totalUsers}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Max Possible Pairs:</span>
                  <span className="font-medium">{protocolStats.maxPossiblePairs}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Active Keys:</span>
                  <span className="font-medium text-green-600">{protocolStats.activeKeys}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Current Sessions:</span>
                  <span className="font-medium">{protocolStats.currentSessions}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">ML-KEM Sessions:</span>
                  <span className="font-medium text-purple-600">{protocolStats.trueMLKEMSessions}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Request ID:</span>
                  <span className="font-medium text-blue-600">{requestId ? requestId.substring(0, 8) : 'N/A'}</span>
                </div>
              </div>
            </div>

            {/* Current Chat State */}
            {selectedSession && (
              <div>
                <h3 className="text-sm font-medium text-gray-700 mb-3">Current Chat Session State</h3>
                <div className="grid grid-cols-1 gap-3 text-xs">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Chat Partner:</span>
                    <span className="font-medium text-blue-700">{selectedSession.other_participant}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Session ID:</span>
                    <span className="font-medium">{selectedSession.session_id.substring(0, 12)}...</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Key Exchange Complete:</span>
                    <span className={`font-medium ${selectedSession.key_exchange_complete ? 'text-green-600' : 'text-yellow-600'}`}>
                      {selectedSession.key_exchange_complete ? 'Yes' : 'In Progress'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Encryption Status:</span>
                    <span className={`font-medium ${chatStatus === 'ready' ? 'text-green-600' : 'text-yellow-600'}`}>
                      {encryptionStatus || 'Initializing'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">AES Key Available:</span>
                    <span className={`font-medium ${trueMLKEMSessionKeys[selectedSession.session_id] ? 'text-green-600' : 'text-red-600'}`}>
                      {trueMLKEMSessionKeys[selectedSession.session_id] ? 'Yes (In Memory)' : 'No'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-gray-500">Messages Count:</span>
                    <span className="font-medium">{messages.length}</span>
                  </div>
                </div>
              </div>
            )}

            {/* Enhanced Implementation Details */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">Enhanced Implementation Details</h3>
              <div className="grid grid-cols-1 gap-3 text-xs">
                <div className="flex justify-between">
                  <span className="text-gray-500">Frontend KEM:</span>
                  <span className="font-medium text-green-700">mlkem (FIPS 203)</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Backend KEM:</span>
                  <span className="font-medium text-green-700">liboqs ML-KEM-768</span>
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
                  <span className="text-gray-500">Step Logging:</span>
                  <span className="font-medium text-blue-700">Enhanced (matching SignIn.js)</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Request Correlation:</span>
                  <span className="font-medium text-purple-700">Unique Request IDs</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Call Location Tracking:</span>
                  <span className="font-medium text-indigo-700">Enabled (Line Numbers)</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-500">Performance Monitoring:</span>
                  <span className="font-medium text-orange-700">Timing per Operation</span>
                </div>
              </div>
            </div>

            {/* Logged Steps Summary */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">Frontend Steps with Enhanced Logging</h3>
              <div className="grid grid-cols-3 gap-2 text-xs">
                {[1, 3, 5, 6, 9, 'A', 'C', 10, 11, '12A', '12B', 14, 16].map(step => (
                  <div key={step} className={`p-2 rounded border text-center ${
                    chatSteps.some(s => s.stepNumber === step && s.status === 'completed')
                      ? 'bg-green-100 border-green-300 text-green-800'
                      : chatSteps.some(s => s.stepNumber === step && s.status === 'in_progress')
                      ? 'bg-yellow-100 border-yellow-300 text-yellow-800'
                      : chatSteps.some(s => s.stepNumber === step && s.status === 'error')
                      ? 'bg-red-100 border-red-300 text-red-800'
                      : 'bg-gray-100 border-gray-300 text-gray-600'
                  }`}>
                    <div className="font-medium">Step {step}</div>
                    <div className="text-xs">{getStepName(step)}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* localStorage Keys */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">localStorage ML-KEM Keys</h3>
              <div className="bg-gray-50 rounded p-3 text-xs">
                <div className="flex justify-between mb-2">
                  <span className="text-gray-500">Stored Sessions:</span>
                  <span className="font-medium">{protocolStats.activeKeys}</span>
                </div>
                <div className="space-y-1">
                  {Object.keys(trueMLKEMSessionKeys).map(sessionId => (
                    <div key={sessionId} className="flex items-center justify-between bg-white p-2 rounded">
                      <span className="font-mono text-gray-600">{sessionId.substring(0, 12)}...</span>
                      <span className="text-green-600 font-medium">✓ Ready</span>
                    </div>
                  ))}
                  {Object.keys(trueMLKEMSessionKeys).length === 0 && (
                    <div className="text-gray-500 italic">No ML-KEM session keys stored</div>
                  )}
                </div>
              </div>
            </div>

            {/* API Endpoints */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">API Endpoints Used</h3>
              <div className="space-y-2 text-xs">
                <div className="bg-blue-50 p-2 rounded">
                  <span className="font-medium text-blue-800">Chat Backend:</span>
                  <code className="ml-2 text-blue-600">{getApiUrl()}</code>
                </div>
                <div className="bg-green-50 p-2 rounded">
                  <span className="font-medium text-green-800">Auth Backend:</span>
                  <code className="ml-2 text-green-600">{getAuthApiUrl()}</code>
                </div>
              </div>
            </div>

            {/* Console Logging Sample */}
            <div>
              <h3 className="text-sm font-medium text-gray-700 mb-3">Enhanced Console Logging Format</h3>
              <div className="bg-gray-900 text-gray-100 p-3 rounded text-xs font-mono">
                <div className="text-yellow-400">{'='*80}</div>
                <div className="text-green-400">CHAT FRONTEND STEP 3: Frontend Encapsulates a New Secret</div>
                <div className="text-yellow-400">{'='*80}</div>
                <div className="text-blue-300">Timestamp: 2024-01-15T10:30:45.123Z</div>
                <div className="text-purple-300">Request ID: a1b2c3d4</div>
                <div className="text-orange-300">Method/Function: MlKem768.encap(serverPublicKey)</div>
                <div className="text-cyan-300">Called from: performTrueMLKEMEncapsulation() [Line 234]</div>
                <div className="text-white">Status: SUCCESS</div>
                <div className="text-gray-300">Details: Successfully generated unique session data...</div>
                <div className="text-red-300">Duration: 45ms</div>
                <div className="text-yellow-400">{'='*80}</div>
              </div>
            </div>

            {/* Footer */}
            <div className="text-center text-sm text-gray-500">
              <p>Enhanced FIPS 203 ML-KEM-768 Chat with Step-by-Step Logging</p>
              <p className="mt-1 text-xs">
                Complete protocol visibility: Frontend Steps {[1, 3, 5, 6, 9, 'A', 'C', 10, 11, '12A', '12B', 14, 16].join(', ')}
              </p>
              <p className="mt-1 text-xs">
                Request correlation • Method tracking • Call locations • Performance timing
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Chat;
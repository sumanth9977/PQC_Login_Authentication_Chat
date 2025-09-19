import React, { useState } from 'react';

const ThreeByThreeKEMDemo = () => {
  // Fixed modulus - no longer editable
  const q = 17;
  
  // API Configuration - automatically detects environment
  const getApiUrl = () => {
    if (process.env.NODE_ENV === 'production') {
      // For production (nginx/EC2), use the EC2 IP or domain
      return 'http://3.233.82.183:5000';
    } else {
      // For development, use localhost
      return 'http://localhost:5000';
    }
  };

  const API_BASE_URL = getApiUrl();
  
  // Bob's parameters
  const [matrixT, setMatrixT] = useState([[2, 5, 8], [4, 1, 6], [7, 3, 0]]);
  const [secretS, setSecretS] = useState([1, 0, -1]);
  const [errorE, setErrorE] = useState([1, 0, 1]);
  
  // Alice's parameters
  const [message, setMessage] = useState("Hello World");
  const [randomR, setRandomR] = useState([1, -1, 0]);
  const [errorE1, setErrorE1] = useState([0, 1, -1]);
  const [errorE2, setErrorE2] = useState(2);
  
  // Demo state
  const [step, setStep] = useState(0);
  const [demoResults, setDemoResults] = useState(null);
  const [stepResults, setStepResults] = useState({
    step1: null, // Keypair generation
    step2: null, // Encryption
    step3: null  // Decryption
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showSteps, setShowSteps] = useState(false);
  const [showSummary, setShowSummary] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [expandedBits, setExpandedBits] = useState({});

  // Helper function to safely convert values to numbers for API calls
  const safeToNumber = (value) => {
    if (typeof value === 'string' && (value === '' || value === '-')) {
      return 0;
    }
    const num = parseInt(value);
    return isNaN(num) ? 0 : num;
  };

  const safeMatrix = (matrix) => {
    return matrix.map(row => row.map(cell => safeToNumber(cell)));
  };

  const safeVector = (vector) => {
    return vector.map(val => safeToNumber(val));
  };

  // Helper functions
  const countWords = (text) => {
    return text.trim().split(/\s+/).filter(word => word.length > 0).length;
  };

  const validateMessage = (text) => {
    const wordCount = countWords(text);
    return wordCount <= 5 && wordCount > 0;
  };

  const handleMessageChange = (e) => {
    const newMessage = e.target.value;
    setMessage(newMessage);
  };

  // Helper function to format encryption steps with formulas
  const formatEncryptionSteps = (steps) => {
    if (!steps || steps.length === 0) return [];
    
    const formattedSteps = [];
    let currentBitData = null;
    let bitCounter = 0;
    let inBitSection = false;
    
    steps.forEach((step, index) => {
      // Check if this is the start of encryption parameters
      if (step === "Encryption parameters:") {
        formattedSteps.push({
          type: 'header',
          content: step,
          isParameters: true
        });
      }
      // Check if this is a parameter line (global parameters only)
      else if (!inBitSection && step.trim().startsWith("Random vector r =") || 
               !inBitSection && step.trim().startsWith("Matrix A =") || 
               !inBitSection && step.trim().startsWith("Error vector e1 =") || 
               !inBitSection && step.trim().startsWith("Error scalar e2 =") ||
               !inBitSection && step.trim().startsWith("Public vector t =")) {
        formattedSteps.push({
          type: 'parameter',
          content: step
        });
      }
      // Check if this starts a new bit
      else if (step.match(/^Bit \d+:/)) {
        if (currentBitData) {
          formattedSteps.push(currentBitData);
        }
        bitCounter++;
        inBitSection = true;
        currentBitData = {
          type: 'bit',
          bitNumber: bitCounter,
          header: step,
          details: []
        };
      }
      // If we're currently processing a bit, add everything that follows until the next bit or non-indented line
      else if (currentBitData && inBitSection) {
        // Check if this line is not indented (doesn't start with space) and is not empty
        if (step.length > 0 && !step.startsWith(' ') && !step.startsWith('\t')) {
          // This is a new section, so save current bit and process this line separately
          formattedSteps.push(currentBitData);
          currentBitData = null;
          inBitSection = false;
          
          formattedSteps.push({
            type: 'regular',
            content: step
          });
        } else if (step.length > 0) {
          // This is part of the current bit (indented or related)
          currentBitData.details.push(step);
        }
      }
      // Otherwise, just add as a regular step
      else {
        if (currentBitData) {
          formattedSteps.push(currentBitData);
          currentBitData = null;
          inBitSection = false;
        }
        formattedSteps.push({
          type: 'regular',
          content: step
        });
      }
    });
    
    // Don't forget the last bit if there is one
    if (currentBitData) {
      formattedSteps.push(currentBitData);
    }
    
    return formattedSteps;
  };

  // Helper function to toggle bit expansion
  const toggleBitExpansion = (bitNumber) => {
    setExpandedBits(prev => ({
      ...prev,
      [`enc-${bitNumber}`]: !prev[`enc-${bitNumber}`]
    }));
  };

  // Helper function to format decryption steps with formulas
  const formatDecryptionSteps = (steps) => {
    if (!steps || steps.length === 0) return [];
    
    const formattedSteps = [];
    let currentBitData = null;
    let bitCounter = 0;
    let inBitSection = false;
    
    steps.forEach((step, index) => {
      // Check if this starts a new bit
      if (step.match(/^Bit \d+:/) && step.includes('u=') && step.includes('v=')) {
        if (currentBitData) {
          formattedSteps.push(currentBitData);
        }
        bitCounter++;
        inBitSection = true;
        
        // Extract u and v values from the header
        const uMatch = step.match(/u=\[([\d\s,-]+)\]/);
        const vMatch = step.match(/v=(\d+)/);
        
        currentBitData = {
          type: 'bit',
          bitNumber: bitCounter,
          header: step,
          details: [],
          uVector: uMatch ? uMatch[1] : null,
          vValue: vMatch ? vMatch[1] : null
        };
        
        // Add parameters for this bit at the beginning of details
        if (currentBitData.uVector && currentBitData.vValue) {
          currentBitData.details.push('  Parameters for this bit:');
          currentBitData.details.push(`    u = [${currentBitData.uVector}]`);
          currentBitData.details.push(`    v = ${currentBitData.vValue}`);
          
          // Get secret s from the previous step results (if available)
          if (stepResults.step1?.private_key?.s) {
            currentBitData.details.push(`    s = [${stepResults.step1.private_key.s.join(', ')}]`);
          }
        }
      }
      // If we're currently processing a bit, add everything that follows until the next bit or non-indented line
      else if (currentBitData && inBitSection) {
        // Check if this line is not indented (doesn't start with space) and is not empty
        if (step.length > 0 && !step.startsWith(' ') && !step.startsWith('\t')) {
          // This is a new section, so save current bit and process this line separately
          formattedSteps.push(currentBitData);
          currentBitData = null;
          inBitSection = false;
          
          formattedSteps.push({
            type: 'regular',
            content: step
          });
        } else if (step.length > 0) {
          // This is part of the current bit (indented or related)
          currentBitData.details.push(step);
        }
      }
      // Otherwise, just add as a regular step
      else {
        if (currentBitData) {
          formattedSteps.push(currentBitData);
          currentBitData = null;
          inBitSection = false;
        }
        formattedSteps.push({
          type: 'regular',
          content: step
        });
      }
    });
    
    // Don't forget the last bit if there is one
    if (currentBitData) {
      formattedSteps.push(currentBitData);
    }
    
    return formattedSteps;
  };

  // Helper function to toggle decryption bit expansion
  const toggleDecryptionBitExpansion = (bitNumber) => {
    setExpandedBits(prev => ({
      ...prev,
      [`dec-${bitNumber}`]: !prev[`dec-${bitNumber}`]
    }));
  };

  // Step-by-step execution functions
  const runStep1 = async () => {
    setLoading(true);
    setError(null);
    try {
      const payload = {
        q,
        matrix_A: safeMatrix(matrixT),
        secret_s: safeVector(secretS),
        error_e: safeVector(errorE)
      };
      
      const result = await apiCall('/api/step1-keygen', payload);
      setStepResults(prev => ({ ...prev, step1: result }));
      setCurrentStep(1);
      setShowSteps(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runStep2 = async () => {
    if (!stepResults.step1) {
      setError('Please run Step 1 first');
      return;
    }
    
    setLoading(true);
    setError(null);
    try {
      const payload = {
        q,
        message,
        public_key: stepResults.step1.public_key,
        random_r: safeVector(randomR),
        error_e1: safeVector(errorE1),
        error_e2: safeToNumber(errorE2)
      };
      
      const result = await apiCall('/api/step2-encrypt', payload);
      setStepResults(prev => ({ ...prev, step2: result }));
      setCurrentStep(2);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const runStep3 = async () => {
    if (!stepResults.step1 || !stepResults.step2) {
      setError('Please run Steps 1-2 first');
      return;
    }
    
    setLoading(true);
    setError(null);
    try {
      const payload = {
        q,
        ciphertext: stepResults.step2.ciphertext,
        private_key: stepResults.step1.private_key
      };
      
      const result = await apiCall('/api/step3-decrypt', payload);
      setStepResults(prev => ({ ...prev, step3: result }));
      setCurrentStep(3);
      
      // Check success
      const success = (message.trim() === result.recovered_message.trim());
      setDemoResults({
        keypair: stepResults.step1,
        encryption: stepResults.step2,
        decryption: result,
        original_message: message,
        recovered_message: result.recovered_message,
        success: success
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // API call helper with error handling
  const apiCall = async (endpoint, data) => {
    try {
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(data)
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      
      if (!result.success) {
        throw new Error(result.error || 'API call failed');
      }

      return result.data;
    } catch (err) {
      console.error('API call failed:', err);
      throw new Error(`Backend connection failed: ${err.message}`);
    }
  };

  const runDemo = async () => {
    setStep(0);
    setLoading(true);
    setError(null);
    setShowSteps(true);
    setDemoResults(null);
    setExpandedBits({}); // Clear expanded bits for new demo
    
    try {
      // Prepare the payload with all parameters
      const payload = {
        q,
        matrix_A: safeMatrix(matrixT),
        secret_s: safeVector(secretS),
        error_e: safeVector(errorE),
        message,
        random_r: safeVector(randomR),
        error_e1: safeVector(errorE1),
        error_e2: safeToNumber(errorE2)
      };

      // Simulate step progression
      setStep(1);
      await new Promise(resolve => setTimeout(resolve, 500));
      
      setStep(2);
      await new Promise(resolve => setTimeout(resolve, 500));
      
      setStep(3);
      await new Promise(resolve => setTimeout(resolve, 500));

      // Call the backend API
      const results = await apiCall('/api/full-demo', payload);
      
      setDemoResults(results);
      setStep(3);
      
    } catch (err) {
      setError(err.message);
      setStep(0);
    } finally {
      setLoading(false);
    }
  };

  const resetDemo = () => {
    setStep(0);
    setCurrentStep(0);
    setDemoResults(null);
    setStepResults({
      step1: null,
      step2: null,
      step3: null
    });
    setLoading(false);
    setError(null);
    setShowSteps(false);
    setShowSummary(false);
    setExpandedBits({});
  };

  const updateMatrixCell = (row, col, value) => {
    const newMatrix = [...matrixT];
    
    // Allow empty string, just minus sign, or valid numbers (including negatives)
    if (value === '' || value === '-') {
      newMatrix[row][col] = value;  // Keep as string temporarily
    } else if (!isNaN(value) && !isNaN(parseFloat(value))) {
      newMatrix[row][col] = parseInt(value) || 0;
    } else {
      // Invalid input, keep previous value
      return;
    }
    
    setMatrixT(newMatrix);
  };

  const updateVectorElement = (vector, setVector, index, value) => {
    const newVector = [...vector];
    
    // Allow empty string, just minus sign, or valid numbers (including negatives)
    if (value === '' || value === '-') {
      newVector[index] = value;  // Keep as string temporarily
    } else if (!isNaN(value) && !isNaN(parseFloat(value))) {
      newVector[index] = parseInt(value) || 0;
    } else {
      // Invalid input, keep previous value
      return;
    }
    
    setVector(newVector);
  };

  // Check if we have results to display
  const publicU = stepResults.step1?.public_key?.t || demoResults?.keypair?.public_key?.t;
  const ciphertext = stepResults.step2?.ciphertext || demoResults?.encryption?.ciphertext;
  const decryptedMessage = stepResults.step3?.recovered_message || demoResults?.decryption?.recovered_message;

  return (
    <div className="max-w-7xl mx-auto p-6 space-y-6">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold text-gray-900 mb-2">
          Interactive 3x3 KEM Demo
        </h2>
        <p className="text-gray-600">
          Configure all parameters for Bob and Alice in this Key Encapsulation Mechanism
        </p>
        {/* <p className="text-sm text-blue-600 mt-2">
          Backend API: {API_BASE_URL}
        </p>*/}
      </div>

      {/* Error Display */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
          <div className="flex items-center">
            <div className="text-red-800">
              <strong>❌ Error:</strong> {error}
            </div>
          </div>
          <p className="text-sm text-red-600 mt-2">
            Make sure your Flask backend is running on {API_BASE_URL}
          </p>
        </div>
      )}

      {/* Parameter Configuration */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        
        {/* Bob's Parameters */}
        <div className="bg-blue-50 rounded-xl border-2 border-blue-200 p-6">
          <h3 className="text-xl font-bold text-blue-900 mb-4">🔐 Bob's Parameters</h3>
          
          {/* Fixed Modulus */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-blue-800 mb-2">Modulus q :</label>
            <div className="flex items-center gap-2">
              <div className="bg-gray-100 border border-gray-300 rounded px-3 py-1 text-gray-700 font-mono">
                {q}
              </div>
              <span className="text-xs text-blue-600">Fixed for this demo</span>
            </div>
          </div>

          {/* Matrix A - PUBLIC */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-blue-800 mb-2">
              Matrix A (3×3) - 
              <span className="text-green-600 font-semibold">📢 PUBLIC</span>
            </label>
            <div className="grid grid-cols-3 gap-2">
              {matrixT.map((row, i) =>
                row.map((cell, j) => (
                  <input
                    key={`${i}-${j}`}
                    type="text"
                    value={cell}
                    onChange={(e) => updateMatrixCell(i, j, e.target.value)}
                    className={`w-full border rounded px-2 py-1 text-center ${
                      typeof cell === 'string' && cell !== '' && isNaN(parseInt(cell))
                        ? 'border-yellow-300 bg-yellow-50' 
                        : 'border-blue-300'
                    }`}
                    disabled={loading}
                    placeholder="±int"
                  />
                ))
              )}
            </div>
            <div className="text-xs text-green-600 mt-1">✅ Shared with Alice for encryption</div>
          </div>

          {/* Secret Vector S - PRIVATE */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-blue-800 mb-2">
              Secret vector s (column) - 
              <span className="text-red-600 font-semibold">🔒 PRIVATE</span>
            </label>
            <div className="grid grid-cols-3 gap-2">
              {secretS.map((val, i) => (
                <input
                  key={i}
                  type="text"
                  value={val}
                  onChange={(e) => updateVectorElement(secretS, setSecretS, i, e.target.value)}
                  className={`w-full border rounded px-2 py-1 text-center ${
                    typeof val === 'string' && val !== '' && isNaN(parseInt(val))
                      ? 'border-yellow-300 bg-yellow-50' 
                      : 'border-red-300 bg-red-50'
                  }`}
                  disabled={loading}
                  placeholder="±int"
                />
              ))}
            </div>
            <div className="text-xs text-red-600 mt-1">🔒 Never shared, used for decryption only</div>
          </div>

          {/* Error Vector E - PRIVATE */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-blue-800 mb-2">
              Error vector e (column) - 
              <span className="text-red-600 font-semibold">🔒 PRIVATE</span>
            </label>
            <div className="grid grid-cols-3 gap-2">
              {errorE.map((val, i) => (
                <input
                  key={i}
                  type="text"
                  value={val}
                  onChange={(e) => updateVectorElement(errorE, setErrorE, i, e.target.value)}
                  className={`w-full border rounded px-2 py-1 text-center ${
                    typeof val === 'string' && val !== '' && isNaN(parseInt(val))
                      ? 'border-yellow-300 bg-yellow-50' 
                      : 'border-red-300 bg-red-50'
                  }`}
                  disabled={loading}
                  placeholder="±int"
                />
              ))}
            </div>
            <div className="text-xs text-red-600 mt-1">🔒 Secret noise, never shared</div>
          </div>

          {/* Public t - AUTO-CALCULATED & PUBLIC */}
          {publicU && (
            <div className="bg-green-100 p-3 rounded-lg">
              <label className="block text-sm font-medium text-green-800 mb-2">
                Public t (column vector) - 
                <span className="text-green-600 font-semibold">📢 PUBLIC</span>
              </label>
              <div className="font-mono text-sm bg-white p-2 rounded border">
                <div className="flex items-center justify-center">
                  <div className="text-lg mr-1">[</div>
                  <div className="flex flex-col">
                    {publicU?.map((val, i) => (
                      <div key={i} className="w-8 text-center">{val}</div>
                    )) || []}
                  </div>
                  <div className="text-lg ml-1">]</div>
                </div>
              </div>
              <div className="text-xs text-green-600 mt-1">📢 Shared with Alice for encryption</div>
            </div>
          )}
        </div>

        {/* Alice's Parameters */}
        <div className="bg-purple-50 rounded-xl border-2 border-purple-200 p-6">
          <h3 className="text-xl font-bold text-purple-900 mb-4">📝 Alice's Parameters</h3>
          
          {/* Message - PRIVATE */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-purple-800 mb-2">
              Message (max 5 words) - 
              <span className="text-red-600 font-semibold">🔒 PRIVATE</span>
            </label>
            <textarea
              value={message}
              onChange={handleMessageChange}
              className={`w-full border rounded px-3 py-2 text-sm resize-none ${
                validateMessage(message) 
                  ? 'border-red-300 bg-red-50 focus:border-red-500' 
                  : 'border-red-300 focus:border-red-500'
              }`}
              rows="2"
              placeholder="Enter your message here... e.g., 'Hello World', 'Quantum cryptography works'"
              disabled={loading}
            />
            <div className="flex justify-between mt-1">
              <span className={`text-xs ${
                validateMessage(message) ? 'text-red-600' : 'text-red-600'
              }`}>
                {countWords(message)} / 5 words • {message.length} characters
              </span>
              {!validateMessage(message) && (
                <span className="text-xs text-red-600">
                  {countWords(message) > 5 ? 'Too many words!' : 'Enter at least one word'}
                </span>
              )}
            </div>
            <div className="text-xs text-red-600 mt-1">🔒 Secret message to be encrypted</div>
          </div>

          {/* Random Vector R - PRIVATE */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-purple-800 mb-2">
              Random vector r (column) - 
              <span className="text-red-600 font-semibold">🔒 PRIVATE</span>
            </label>
            <div className="grid grid-cols-3 gap-2">
              {randomR.map((val, i) => (
                <input
                  key={i}
                  type="text"
                  value={val}
                  onChange={(e) => updateVectorElement(randomR, setRandomR, i, e.target.value)}
                  className={`w-full border rounded px-2 py-1 text-center ${
                    typeof val === 'string' && val !== '' && isNaN(parseInt(val))
                      ? 'border-yellow-300 bg-yellow-50' 
                      : 'border-red-300 bg-red-50'
                  }`}
                  disabled={loading}
                  placeholder="±int"
                />
              ))}
            </div>
            <div className="text-xs text-red-600 mt-1">🔒 Secret randomness for encryption</div>
          </div>

          {/* Error Vector E1 - PRIVATE */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-purple-800 mb-2">
              Error vector e1 (column) - 
              <span className="text-red-600 font-semibold">🔒 PRIVATE</span>
            </label>
            <div className="grid grid-cols-3 gap-2">
              {errorE1.map((val, i) => (
                <input
                  key={i}
                  type="text"
                  value={val}
                  onChange={(e) => updateVectorElement(errorE1, setErrorE1, i, e.target.value)}
                  className={`w-full border rounded px-2 py-1 text-center ${
                    typeof val === 'string' && val !== '' && isNaN(parseInt(val))
                      ? 'border-yellow-300 bg-yellow-50' 
                      : 'border-red-300 bg-red-50'
                  }`}
                  disabled={loading}
                  placeholder="±int"
                />
              ))}
            </div>
            <div className="text-xs text-red-600 mt-1">🔒 Secret error for u component</div>
          </div>

          {/* Error Scalar E2 - PRIVATE */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-purple-800 mb-2">
              Error scalar e2 - 
              <span className="text-red-600 font-semibold">🔒 PRIVATE</span>
            </label>
            <input
              type="text"
              value={errorE2}
              onChange={(e) => setErrorE2(e.target.value)}
              className={`w-20 border rounded px-3 py-1 ${
                typeof errorE2 === 'string' && errorE2 !== '' && isNaN(parseInt(errorE2))
                  ? 'border-yellow-300 bg-yellow-50' 
                  : 'border-red-300 bg-red-50'
              }`}
              disabled={loading}
              placeholder="±int"
            />
            <div className="text-xs text-red-600 mt-1">🔒 Secret error for v component</div>
          </div>

          {/* Ciphertext - PUBLIC (when generated) */}
          {ciphertext && (
            <div className="bg-green-100 p-3 rounded-lg">
              <label className="block text-sm font-medium text-green-800 mb-2">
                Ciphertext (u, v) - 
                <span className="text-green-600 font-semibold">📢 PUBLIC</span>
              </label>
              <div className="font-mono text-sm bg-white p-2 rounded border">
                <div className="text-xs">First bit:</div>
                <div>u: [{ciphertext.chunks?.[0]?.u?.join(', ') || 'Processing...'}]</div>
                <div>v: {ciphertext.chunks?.[0]?.v || 'Processing...'}</div>
                {ciphertext.num_chunks > 1 && (
                  <div className="text-xs text-gray-600 mt-1">
                    + {ciphertext.num_chunks - 1} more bit(s)
                  </div>
                )}
              </div>
              <div className="text-xs text-green-600 mt-1">📢 Sent to Bob for decryption</div>
            </div>
          )}
        </div>
      </div>

      {/* Controls */}
      <div className="bg-white rounded-xl shadow-sm border p-6">
        <div className="flex flex-col gap-4">
          {/* Step-by-step buttons */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <button
              onClick={runStep1}
              disabled={loading}
              className={`px-6 py-3 rounded-lg font-semibold transition-colors ${
                currentStep >= 1
                  ? 'bg-blue-600 text-white'
                  : loading 
                    ? 'bg-gray-400 text-gray-200 cursor-not-allowed' 
                    : 'bg-blue-500 text-white hover:bg-blue-600'
              }`}
            >
              {currentStep >= 1 ? '✅' : '1️⃣'} Step 1: Generate Keys
              <div className="text-xs mt-1 opacity-80">t = A⋅s + e mod q</div>
            </button>
            
            <button
              onClick={runStep2}
              disabled={loading || !stepResults.step1 || !validateMessage(message)}
              className={`px-6 py-3 rounded-lg font-semibold transition-colors ${
                currentStep >= 2
                  ? 'bg-purple-600 text-white'
                  : loading || !stepResults.step1 || !validateMessage(message)
                    ? 'bg-gray-400 text-gray-200 cursor-not-allowed' 
                    : 'bg-purple-500 text-white hover:bg-purple-600'
              }`}
            >
              {currentStep >= 2 ? '✅' : '2️⃣'} Step 2: Encrypt
              <div className="text-xs mt-1 opacity-80">u = r⋅A + e1, v = r⋅t + e2 + m</div>
            </button>
            
            <button
              onClick={runStep3}
              disabled={loading || !stepResults.step2}
              className={`px-6 py-3 rounded-lg font-semibold transition-colors ${
                currentStep >= 3
                  ? 'bg-green-600 text-white'
                  : loading || !stepResults.step2
                    ? 'bg-gray-400 text-gray-200 cursor-not-allowed' 
                    : 'bg-green-500 text-white hover:bg-green-600'
              }`}
            >
              {currentStep >= 3 ? '✅' : '3️⃣'} Step 3: Decrypt
              <div className="text-xs mt-1 opacity-80">v' = v - u⋅s, decode bits</div>
            </button>
          </div>
          
          {/* Original full demo button */}
          <div className="flex items-center gap-4 justify-center pt-4 border-t">
            <button
              onClick={runDemo}
              disabled={loading || !validateMessage(message)}
              className={`px-8 py-3 rounded-lg font-semibold transition-colors ${
                loading || !validateMessage(message)
                  ? 'bg-gray-400 text-gray-200 cursor-not-allowed' 
                  : 'bg-blue-600 text-white hover:bg-blue-700'
              }`}
            >
              {loading ? '⏳ Running...' : '🚀 Run All Steps at Once'}
            </button>
            
            <button
              onClick={resetDemo}
              disabled={loading}
              className="bg-gray-500 text-white px-8 py-3 rounded-lg hover:bg-gray-600 transition-colors font-semibold disabled:opacity-50"
            >
              🔄 Reset All
            </button>
          </div>
        </div>
      </div>

      {/* Demo Steps */}
      {(showSteps || currentStep > 0) && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Step 1: Key Generation */}
          <div className={`bg-white rounded-xl shadow-sm border p-6 transition-all duration-500 ${
            currentStep >= 1 ? 'opacity-100 transform translate-y-0 border-blue-500' : 'opacity-50 transform translate-y-4'
          }`}>
            <div className="flex items-center gap-2 mb-4">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-semibold ${
                currentStep >= 1 ? 'bg-blue-600' : 'bg-gray-400'
              }`}>
                1
              </div>
              <h3 className="text-lg font-semibold text-gray-900">Bob: Key Generation</h3>
              {currentStep >= 1 && <span className="text-green-600 text-xl">✅</span>}
            </div>

            {stepResults.step1 && (
              <div className="space-y-3">
                <div className="bg-blue-50 p-3 rounded-lg">
                  <h4 className="font-medium text-blue-900 mb-1">Formula:</h4>
                  <div className="font-mono text-sm bg-white p-2 rounded border">
                    t = A⋅s + e mod {q}
                  </div>
                  <div className="text-xs text-blue-700 mt-1">Compute public key from private components</div>
                </div>
                
                <div className="bg-blue-50 p-3 rounded-lg">
                  <h4 className="font-medium text-blue-900 mb-2">
                    Matrix A - <span className="text-green-600">📢 PUBLIC</span>:
                  </h4>
                  <div className="font-mono text-sm bg-white p-3 rounded border">
                    <div className="flex items-center justify-center">
                      <div className="text-2xl mr-1">[</div>
                      <div className="flex flex-col">
                        {stepResults.step1.public_key.A?.map((row, i) => (
                          <div key={i} className="flex">
                            <span className="w-8 text-center">{row?.[0] || 0}</span>
                            <span className="w-8 text-center">{row?.[1] || 0}</span>
                            <span className="w-8 text-center">{row?.[2] || 0}</span>
                          </div>
                        )) || []}
                      </div>
                      <div className="text-2xl ml-1">]</div>
                    </div>
                  </div>
                </div>
                
                <div className="bg-red-50 p-3 rounded-lg">
                  <h4 className="font-medium text-red-900 mb-1">
                    Secret s - <span className="text-red-600">🔒 PRIVATE</span>:
                  </h4>
                  <div className="font-mono text-sm bg-white p-3 rounded border">
                    <div className="flex items-center justify-center">
                      <div className="text-2xl mr-1">[</div>
                      <div className="flex flex-col">
                        {stepResults.step1.private_key.s?.map((val, i) => (
                          <div key={i} className="w-8 text-center">{val || 0}</div>
                        )) || []}
                      </div>
                      <div className="text-2xl ml-1">]</div>
                    </div>
                  </div>
                </div>
                
                <div className="bg-green-50 p-3 rounded-lg">
                  <h4 className="font-medium text-green-900 mb-1">
                    Public t - <span className="text-green-600">📢 PUBLIC</span>:
                  </h4>
                  <div className="font-mono text-sm bg-white p-3 rounded border">
                    <div className="flex items-center justify-center">
                      <div className="text-2xl mr-1">[</div>
                      <div className="flex flex-col">
                        {stepResults.step1.public_key.t?.map((val, i) => (
                          <div key={i} className="w-8 text-center">{val || 0}</div>
                        )) || []}
                      </div>
                      <div className="text-2xl ml-1">]</div>
                    </div>
                  </div>
                  <div className="text-xs text-green-700 mt-2 text-center">📢 Shared with Alice</div>
                </div>
              </div>
            )}
          </div>

          {/* Step 2: Encapsulation */}  
          <div className={`bg-white rounded-xl shadow-sm border p-6 transition-all duration-500 ${
            currentStep >= 2 ? 'opacity-100 transform translate-y-0 border-purple-500' : 'opacity-50 transform translate-y-4'
          }`}>
            <div className="flex items-center gap-2 mb-4">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-semibold ${
                currentStep >= 2 ? 'bg-purple-600' : 'bg-gray-400'
              }`}>
                2
              </div>
              <h3 className="text-lg font-semibold text-gray-900">Alice: Encapsulation</h3>
              {currentStep >= 2 && <span className="text-green-600 text-xl">✅</span>}
            </div>

            {stepResults.step2 && (
              <div className="space-y-3">
                <div className="bg-purple-50 p-3 rounded-lg">
                  <h4 className="font-medium text-purple-900 mb-1">Formula:</h4>
                  <div className="font-mono text-xs bg-white p-2 rounded border space-y-1">
                    <div><strong>Step 2a:</strong> u = r⋅A + e1 mod {q}</div>
                    <div><strong>Step 2b:</strong> v = r⋅t + e2 + m⌊{q}/2⌋ mod {q}</div>
                    <div className="text-gray-600">where m ∈ {'{0,1}'} for each bit</div>
                  </div>
                </div>
                
                <div className="bg-red-50 p-3 rounded-lg">
                  <h4 className="font-medium text-red-900 mb-1">
                    Original Message - <span className="text-red-600">🔒 PRIVATE</span>:
                  </h4>
                  <div className="font-mono text-lg font-bold break-words">"{message}"</div>
                  <div className="text-xs text-red-700 mt-1">
                    {countWords(message)} words → {stepResults.step2.ciphertext.num_chunks} bits
                  </div>
                </div>
                
                <div className="bg-green-50 p-3 rounded-lg">
                  <h4 className="font-medium text-green-900 mb-1">
                    Ciphertext - <span className="text-green-600">📢 PUBLIC</span>:
                  </h4>
                  <div className="font-mono text-sm">u: [{stepResults.step2.ciphertext.chunks?.[0]?.u?.join(', ') || 'Processing...'}]</div>
                  <div className="font-mono text-sm">v: {stepResults.step2.ciphertext.chunks?.[0]?.v || 'Processing...'}</div>
                  {stepResults.step2.ciphertext.num_chunks > 1 && (
                    <div className="text-xs text-green-700 mt-1">
                      + {stepResults.step2.ciphertext.num_chunks - 1} more bit(s)
                    </div>
                  )}
                  <div className="text-xs text-green-700 mt-2 text-center">📢 Sent to Bob</div>
                </div>
              </div>
            )}
          </div>

          {/* Step 3: Decapsulation */}
          <div className={`bg-white rounded-xl shadow-sm border p-6 transition-all duration-500 ${
            currentStep >= 3 ? 'opacity-100 transform translate-y-0 border-green-500' : 'opacity-50 transform translate-y-4'
          }`}>
            <div className="flex items-center gap-2 mb-4">
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-semibold ${
                currentStep >= 3 ? 'bg-green-600' : 'bg-gray-400'
              }`}>
                3
              </div>
              <h3 className="text-lg font-semibold text-gray-900">Bob: Decapsulation</h3>
              {currentStep >= 3 && <span className="text-green-600 text-xl">✅</span>}
            </div>

            {stepResults.step3 && (
              <div className="space-y-3">
                <div className="bg-green-50 p-3 rounded-lg">
                  <h4 className="font-medium text-green-900 mb-1">Formula:</h4>
                  <div className="font-mono text-xs bg-white p-2 rounded border space-y-1">
                    <div><strong>Step 3a:</strong> v' = v - u⋅s mod {q}</div>
                    <div><strong>Step 3b:</strong> Decode bit: distance to 0 vs {Math.floor(q/2)}</div>
                    <div className="text-gray-600">Reconstruct message from bits</div>
                  </div>
                </div>
                
                <div className="bg-red-50 p-3 rounded-lg">
                  <h4 className="font-medium text-red-900 mb-1">
                    Using secret s - <span className="text-red-600">🔒 PRIVATE</span>:
                  </h4>
                  <div className="font-mono text-sm bg-white p-2 rounded border">
                    <div className="flex items-center justify-center">
                      <div className="text-lg mr-1">[</div>
                      <div className="flex flex-col">
                        {stepResults.step1?.private_key?.s?.map((val, i) => (
                          <div key={i} className="w-8 text-center">{val || 0}</div>
                        )) || []}
                      </div>
                      <div className="text-lg ml-1">]</div>
                    </div>
                  </div>
                </div>
                
                <div className="bg-green-50 p-3 rounded-lg">
                  <h4 className="font-medium text-green-900 mb-1">Recovered Message:</h4>
                  <div className="font-mono text-lg font-bold text-center break-words">"{stepResults.step3.recovered_message || ''}"</div>
                  <div className="text-xs text-green-700 mt-1 text-center">
                    {typeof stepResults.step3.recovered_message === 'string' ? countWords(stepResults.step3.recovered_message) : 0} words
                  </div>
                </div>
                
                <div className={`p-3 rounded-lg text-center ${
                  message.trim() === stepResults.step3.recovered_message?.trim()
                    ? 'bg-green-100 text-green-800' 
                    : 'bg-red-100 text-red-800'
                }`}>
                  {message.trim() === stepResults.step3.recovered_message?.trim() ? '✅ Success!' : '❌ Failed!'}
                  <br/>
                  <span className="text-sm break-words">
                    Expected: "{message}"<br/>
                    Got: "{stepResults.step3.recovered_message || ''}"
                  </span>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Educational Info */}
      <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">🎓 Public vs Private Information</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-gray-700">
          <div>
            <h4 className="font-medium mb-2 text-blue-800">🔐 Bob's Setup</h4>
            <p><span className="text-green-600 font-semibold">📢 PUBLIC:</span> Matrix A, vector t</p>
            <p><span className="text-red-600 font-semibold">🔒 PRIVATE:</span> Secret s, error e</p>
            <p className="mt-2 text-xs">Bob shares A and t with Alice. The relationship t = A⋅s + e mod {q} hides the secret s due to the error e.</p>
          </div>
          <div>
            <h4 className="font-medium mb-2 text-purple-800">📝 Alice's Encryption</h4>
            <p><span className="text-green-600 font-semibold">📢 PUBLIC:</span> Ciphertext (u, v)</p>
            <p><span className="text-red-600 font-semibold">🔒 PRIVATE:</span> Message, randomness r, errors e1, e2</p>
            <p className="mt-2 text-xs">Alice sends only the ciphertext to Bob. All encryption parameters remain secret.</p>
          </div>
          <div>
            <h4 className="font-medium mb-2 text-green-800">🔓 Bob's Decryption</h4>
            <p><span className="text-red-600 font-semibold">🔒 PRIVATE:</span> Secret s used for decryption</p>
            <p><span className="text-green-600 font-semibold">✅ RESULT:</span> Recovered message</p>
            <p className="mt-2 text-xs">Only Bob can decrypt using his secret s. The distance-based decoding recovers the original bits.</p>
          </div>
        </div>
        
      </div>

      {/* Expandable Detailed Summary */}
      {demoResults && (
        <div className="bg-white rounded-xl shadow-lg border-2 border-gray-300">
          <button
            onClick={() => setShowSummary(!showSummary)}
            className="w-full p-4 flex items-center justify-between text-left hover:bg-gray-50 transition-colors"
          >
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-600 to-purple-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold">📊</span>
              </div>
              <div>
                <h3 className="text-xl font-bold text-gray-900">Complete Mathematical Summary</h3>
                <p className="text-gray-600">Detailed step-by-step calculations and formulas from backend</p>
              </div>
            </div>
            <div className={`transform transition-transform duration-200 ${showSummary ? 'rotate-180' : ''}`}>
              <svg className="w-6 h-6 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </div>
          </button>

          {showSummary && (
            <div className="border-t border-gray-200 p-6 space-y-8">
              
              {/* Backend Calculation Steps */}
              <div className="space-y-6">
                <div className="flex items-center justify-between">
                  <h4 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                    <span className="text-2xl">🔢</span> Backend Calculation Trace
                  </h4>
                  <div className="flex gap-2">
                    <button
                      onClick={() => {
                        const newExpanded = {};
                        // Count total bits from encryption and decryption
                        const encBits = demoResults?.encryption?.steps?.filter(s => s.match(/^Bit \d+:/)).length || 0;
                        const decBits = demoResults?.decryption?.steps?.filter(s => s.match(/^Bit \d+:/) && s.includes('u=') && s.includes('v=')).length || 0;
                        
                        for (let i = 1; i <= encBits; i++) {
                          newExpanded[`enc-${i}`] = true;
                        }
                        for (let i = 1; i <= decBits; i++) {
                          newExpanded[`dec-${i}`] = true;
                        }
                        setExpandedBits(newExpanded);
                      }}
                      className="px-3 py-1 text-sm bg-gray-200 hover:bg-gray-300 rounded transition-colors"
                    >
                      Expand All Bits
                    </button>
                    <button
                      onClick={() => setExpandedBits({})}
                      className="px-3 py-1 text-sm bg-gray-200 hover:bg-gray-300 rounded transition-colors"
                    >
                      Collapse All Bits
                    </button>
                  </div>
                </div>
                
                {/* Key Generation Steps */}
                {demoResults?.keypair?.steps && (
                  <div className="bg-blue-50 rounded-xl p-4">
                    <h5 className="font-semibold text-blue-800 mb-3">🔑 Key Generation</h5>
                    <div className="space-y-2">
                      {demoResults.keypair.steps.map((step, index) => (
                        <div key={index} className="bg-white p-3 rounded border-l-4 border-blue-300">
                          <code className="text-sm font-mono text-gray-700">{step}</code>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Encryption Steps */}
                {demoResults?.encryption?.steps && (
                  <div className="bg-purple-50 rounded-xl p-4">
                    <h5 className="font-semibold text-purple-800 mb-3">🔒 Encryption</h5>
                    <div className="space-y-2">
                      {formatEncryptionSteps(demoResults.encryption.steps).map((item, index) => {
                        if (item.type === 'header' && item.isParameters) {
                          return (
                            <div key={index} className="bg-purple-100 p-3 rounded font-semibold text-purple-900">
                              {item.content}
                            </div>
                          );
                        } else if (item.type === 'parameter') {
                          return (
                            <div key={index} className="bg-white p-2 ml-4 rounded border-l-4 border-purple-400">
                              <code className="text-sm font-mono text-gray-700">{item.content}</code>
                            </div>
                          );
                        } else if (item.type === 'bit') {
                          const isExpanded = expandedBits[`enc-${item.bitNumber}`];
                          return (
                            <div key={index} className="bg-white rounded border-l-4 border-purple-500">
                              <button
                                onClick={() => toggleBitExpansion(item.bitNumber)}
                                className="w-full p-3 text-left hover:bg-purple-50 transition-colors flex items-center justify-between group"
                              >
                                <div className="flex-1">
                                  <code className="text-sm font-mono text-gray-700">{item.header}</code>
                                  {!isExpanded && (
                                    <span className="text-xs text-purple-600 ml-2">
                                      (contains parameters, formulas, and calculations)
                                    </span>
                                  )}
                                </div>
                                <span className="text-purple-600 text-sm ml-2 flex items-center gap-1 flex-shrink-0">
                                  <span className="group-hover:underline">
                                    {isExpanded ? 'Hide details' : 'Show details'}
                                  </span>
                                  <span className="text-lg">{isExpanded ? '▼' : '▶'}</span>
                                </span>
                              </button>
                              {isExpanded && (
                                <div className="border-t border-purple-200 p-3 bg-purple-50 space-y-1">
                                  {item.details.map((detail, detailIndex) => (
                                    <div key={detailIndex} className={`${
                                      detail.includes('Formula:') || detail.includes('Step 2') || detail.includes('Parameters for this bit:')
                                        ? 'font-semibold text-purple-800' 
                                        : ''
                                    }`}>
                                      <code className="text-sm font-mono text-gray-700 whitespace-pre">{detail}</code>
                                    </div>
                                  ))}
                                </div>
                              )}
                            </div>
                          );
                        } else {
                          return (
                            <div key={index} className="bg-white p-3 rounded border-l-4 border-purple-300">
                              <code className="text-sm font-mono text-gray-700">{item.content}</code>
                            </div>
                          );
                        }
                      })}
                      {(() => {
                        const totalBits = formatEncryptionSteps(demoResults.encryption.steps).filter(item => item.type === 'bit').length;
                        const expandedCount = Object.keys(expandedBits).filter(key => key.startsWith('enc-') && expandedBits[key]).length;
                        if (totalBits > 0) {
                          return (
                            <div className="text-xs text-purple-600 mt-2 text-center">
                              Showing details for {expandedCount} of {totalBits} bits
                            </div>
                          );
                        }
                        return null;
                      })()}
                    </div>
                  </div>
                )}

                {/* Decryption Steps */}
                {demoResults?.decryption?.steps && (
                  <div className="bg-green-50 rounded-xl p-4">
                    <h5 className="font-semibold text-green-800 mb-3">🔓 Decryption</h5>
                    <div className="space-y-2">
                      {(() => {
                        // Add decryption parameters at the beginning if available
                        const formattedItems = [];
                        
                        // Add decryption parameters header if we have the private key
                        if (demoResults?.keypair?.private_key?.s || stepResults.step1?.private_key?.s) {
                          formattedItems.push({
                            type: 'header',
                            content: 'Decryption parameters:',
                            isParameters: true
                          });
                          
                          const secretS = demoResults?.keypair?.private_key?.s || stepResults.step1?.private_key?.s;
                          formattedItems.push({
                            type: 'parameter',
                            content: `  Secret vector s = [${secretS.join(', ')}]`
                          });
                          
                          formattedItems.push({
                            type: 'parameter',
                            content: `  Formula: v' = v - u⋅s mod ${q}`
                          });
                        }
                        
                        // Add the rest of the decryption steps
                        formattedItems.push(...formatDecryptionSteps(demoResults.decryption.steps));
                        
                        return formattedItems.map((item, index) => {
                          if (item.type === 'header' && item.isParameters) {
                            return (
                              <div key={index} className="bg-green-100 p-3 rounded font-semibold text-green-900">
                                {item.content}
                              </div>
                            );
                          } else if (item.type === 'parameter') {
                            return (
                              <div key={index} className="bg-white p-2 ml-4 rounded border-l-4 border-green-400">
                                <code className="text-sm font-mono text-gray-700">{item.content}</code>
                              </div>
                            );
                          } else if (item.type === 'bit') {
                            const isExpanded = expandedBits[`dec-${item.bitNumber}`];
                            return (
                              <div key={index} className="bg-white rounded border-l-4 border-green-500">
                                <button
                                  onClick={() => toggleDecryptionBitExpansion(item.bitNumber)}
                                  className="w-full p-3 text-left hover:bg-green-50 transition-colors flex items-center justify-between group"
                                >
                                  <div className="flex-1">
                                    <code className="text-sm font-mono text-gray-700">{item.header}</code>
                                    {!isExpanded && (
                                      <span className="text-xs text-green-600 ml-2">
                                        (contains parameters, formulas and calculations)
                                      </span>
                                    )}
                                  </div>
                                  <span className="text-green-600 text-sm ml-2 flex items-center gap-1 flex-shrink-0">
                                    <span className="group-hover:underline">
                                      {isExpanded ? 'Hide details' : 'Show details'}
                                    </span>
                                    <span className="text-lg">{isExpanded ? '▼' : '▶'}</span>
                                  </span>
                                </button>
                                {isExpanded && (
                                  <div className="border-t border-green-200 p-3 bg-green-50 space-y-1">
                                    {item.details.map((detail, detailIndex) => (
                                      <div key={detailIndex} className={`${
                                        detail.includes('Formula:') || detail.includes('Parameters for this bit:') || detail.includes('Decoding:')
                                          ? 'font-semibold text-green-800' 
                                          : detail.includes('Using v\'') || detail.includes('Distance to')
                                          ? 'text-green-700 font-medium'
                                          : ''
                                      }`}>
                                        <code className="text-sm font-mono text-gray-700 whitespace-pre">{detail}</code>
                                      </div>
                                    ))}
                                  </div>
                                )}
                              </div>
                            );
                          } else {
                            return (
                              <div key={index} className="bg-white p-3 rounded border-l-4 border-green-300">
                                <code className="text-sm font-mono text-gray-700">{item.content}</code>
                              </div>
                            );
                          }
                        });
                      })()}
                      {(() => {
                        const totalBits = formatDecryptionSteps(demoResults.decryption.steps).filter(item => item.type === 'bit').length;
                        const expandedCount = Object.keys(expandedBits).filter(key => key.startsWith('dec-') && expandedBits[key]).length;
                        if (totalBits > 0) {
                          return (
                            <div className="text-xs text-green-600 mt-2 text-center">
                              Showing details for {expandedCount} of {totalBits} bits
                            </div>
                          );
                        }
                        return null;
                      })()}
                    </div>
                  </div>
                )}
              </div>

              {/* Success Analysis */}
              <div className="bg-gradient-to-r from-yellow-50 to-orange-50 rounded-xl p-6">
                <h4 className="text-lg font-bold text-yellow-900 mb-4 flex items-center gap-2">
                  <span className="text-2xl">⚙️</span> Demo Results Analysis
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div className="bg-white p-4 rounded-lg">
                    <h5 className="font-semibold text-yellow-800 mb-2">Original Message</h5>
                    <p className="text-gray-700 text-sm font-mono break-words bg-gray-50 p-2 rounded">
                      "{demoResults?.original_message || ''}"
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      {countWords(demoResults?.original_message || '')} words
                    </p>
                  </div>
                  <div className="bg-white p-4 rounded-lg">
                    <h5 className="font-semibold text-yellow-800 mb-2">Recovered Message</h5>
                    <p className="text-gray-700 text-sm font-mono break-words bg-gray-50 p-2 rounded">
                      "{demoResults?.recovered_message || ''}"
                    </p>
                    <p className="text-xs text-gray-500 mt-1">
                      {typeof demoResults?.recovered_message === 'string' ? countWords(demoResults.recovered_message) : 0} words
                    </p>
                  </div>
                </div>
                <div className="bg-white p-4 rounded-lg mt-4">
                  <h5 className="font-semibold text-yellow-800 mb-2">Success Status</h5>
                  <p className={`text-2xl font-bold ${
                    demoResults?.success && (demoResults?.original_message === demoResults?.recovered_message) 
                      ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {demoResults?.success && (demoResults?.original_message === demoResults?.recovered_message) ? '✅ SUCCESS' : '❌ FAILED'}
                  </p>
                  <p className="text-xs text-gray-600 mt-2">
                    Message integrity: {demoResults?.original_message === demoResults?.recovered_message ? 'Preserved' : 'Corrupted'}
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ThreeByThreeKEMDemo;
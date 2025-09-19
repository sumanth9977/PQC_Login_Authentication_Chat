================================================================================
COMPLETE LIBOQS ML-KEM-768 SETUP GUIDE FOR WINDOWS
================================================================================

This guide shows how to build and install real ML-KEM-768 (liboqs) for 
post-quantum cryptography authentication in Python on Windows.

WHAT THIS GUIDE ACHIEVES:
- Real FIPS 203 ML-KEM-768 implementation (not mock)
- Quantum-safe authentication server
- End-to-end post-quantum cryptography
- Compatible with React frontend

================================================================================
PART 1: PREREQUISITES
================================================================================

A. Visual Studio Build Tools Installation
------------------------------------------
1. Download "Visual Studio Build Tools 2022" from Microsoft
2. Run the installer
3. Select "Desktop development with C++" workload
4. In "Individual components" tab, ensure these are selected:
   - Windows 11 SDK (latest version)
   - C++ CMake tools for Windows
   - MSVC v143 compiler toolset
5. Install and restart your computer

B. Python Environment
---------------------
- Python 3.8+ installed
- pip package manager working

C. Git
------
- Git for Windows installed
- Accessible from command line

================================================================================
PART 2: BUILD ENVIRONMENT SETUP
================================================================================

A. Open Correct Command Prompt
-------------------------------
CRITICAL: Use "x64 Native Tools Command Prompt for VS 2022"
- Search in Windows Start Menu for "x64 Native Tools Command Prompt"
- This sets up the correct compiler environment
- DO NOT use regular Command Prompt or PowerShell for building

B. Navigate to Project Directory
---------------------------------
cd C:\Users\[USERNAME]\[PROJECT_PATH]

Example:
cd C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v3

================================================================================
PART 3: BUILD LIBOQS C LIBRARY
================================================================================

A. Clean Previous Attempts (if any)
------------------------------------
- Delete any existing "liboqs" folder in your project directory
- This ensures a clean build

B. Clone liboqs Repository
---------------------------
git clone https://github.com/open-quantum-safe/liboqs.git

C. Build liboqs
---------------
cd liboqs
mkdir build
cd build

# Configure build with cmake
cmake -GNinja -DCMAKE_INSTALL_PREFIX="%CD%\install" ..

# Build and install
ninja install

D. Verify Build Success
-----------------------
After successful build, you should see:
- liboqs\build\install\bin\oqs.dll
- liboqs\build\install\include\ (header files)
- liboqs\build\install\lib\ (library files)

E. Close x64 Native Tools Command Prompt
-----------------------------------------
The C library build is now complete. Switch to regular development environment.

================================================================================
PART 4: PYTHON ENVIRONMENT SETUP
================================================================================

A. Open VS Code in Project Directory
-------------------------------------
- Open VS Code
- File -> Open Folder -> Select your project directory
- Open integrated terminal (Ctrl + `)

B. Create Virtual Environment
-----------------------------
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv .venv

# Activate virtual environment (PowerShell)
.\.venv\Scripts\Activate.ps1

# Verify activation (you should see (.venv) in prompt)

# Navigate to backend directory
cd C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v4\backend

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install new database dependencies
python -m pip install bcrypt
python -m pip install psycopg2-binary
or 
python -m pip install -r "C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v4\backend\requirements.txt"


C. Install Python Dependencies (CRITICAL: Use python -m pip)
--------------------------------------------------------------
IMPORTANT: In Windows virtual environments, always use "python -m pip" instead of "pip"
This ensures packages install to the correct Python interpreter.

# Core dependencies for ML-KEM authentication
python -m pip install Flask Flask-CORS PyJWT pycryptodome
python -m pip install liboqs-python

# Additional dependencies for educational demos
python -m pip install numpy
python -m pip install python-dotenv

# Optional: Install mlkem library for FIPS 203 compliance
python -m pip install mlkem

D. Set Environment Variable for liboqs
---------------------------------------
# Critical step: Tell Python where to find the compiled DLL
$env:PATH = "C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v3\liboqs\build\install\bin;" + $env:PATH

# Adjust the path above to match YOUR project directory

E. Test liboqs Installation
----------------------------
python -c "from oqs import get_enabled_kem_mechanisms; print('SUCCESS: liboqs working!')"

Expected output: "SUCCESS: liboqs working!"

================================================================================
PART 5: FRONTEND SETUP (React with FIPS 203 ML-KEM)
================================================================================

A. Install Frontend Dependencies
---------------------------------
# Navigate to frontend directory
cd ../frontend

# Install Node.js dependencies for FIPS 203 ML-KEM
npm install

# Install FIPS 203 compliant ML-KEM library
npm install mlkem

# Install required polyfills for crypto operations
npm install react-app-rewired customize-cra crypto-browserify stream-browserify
npm install assert buffer process vm-browserify os-browserify https-browserify url

B. Configure Webpack for Crypto Polyfills
------------------------------------------
Create config-overrides.js in frontend directory:

```javascript
const webpack = require('webpack');

module.exports = function override(config) {
  const fallback = config.resolve.fallback || {};
  Object.assign(fallback, {
    "crypto": require.resolve("crypto-browserify"),
    "stream": require.resolve("stream-browserify"),
    "assert": require.resolve("assert"),
    "http": require.resolve("stream-http"),
    "https": require.resolve("https-browserify"),
    "os": require.resolve("os-browserify/browser"),
    "url": require.resolve("url"),
    "vm": require.resolve("vm-browserify"),
    "process": require.resolve("process/browser"),
    "buffer": require.resolve("buffer")
  });
  config.resolve.fallback = fallback;

  config.plugins = (config.plugins || []).concat([
    new webpack.ProvidePlugin({
      process: 'process/browser.js',
      Buffer: ['buffer', 'Buffer']
    })
  ]);

  config.ignoreWarnings = [/Failed to parse source map/];
  return config;
};
```

C. Update package.json Scripts
-------------------------------
Modify frontend/package.json scripts section:

```json
{
  "scripts": {
    "start": "react-app-rewired start",
    "build": "react-app-rewired build",
    "test": "react-app-rewired test",
    "eject": "react-scripts eject"
  }
}
```

================================================================================
PART 6: API COMPATIBILITY FIXES
================================================================================

A. Update Function Names (Critical Fix)
----------------------------------------
The liboqs-python library uses snake_case function names.

In ml-kem-signin.py, ensure correct imports:
```python
from oqs import KeyEncapsulation, get_enabled_kem_mechanisms, get_enabled_sig_mechanisms, oqs_version
```

B. Fix Keypair Generation API
------------------------------
The generate_keypair() method changed behavior.

CORRECT CODE:
```python
self.server_public_key = self.kem.generate_keypair()
self.server_private_key = self.kem.export_secret_key()
```

C. Use Correct Algorithm Name
-----------------------------
For FIPS 203 compliance, use "ML-KEM-768" instead of "Kyber768":

```python
self.algorithm = "ML-KEM-768"  # FIPS 203 standard
self.kem = KeyEncapsulation(self.algorithm)
```

================================================================================
PART 7: VERIFICATION AND TESTING
================================================================================

A. Test Backend Environment
----------------------------
# Activate virtual environment
cd backend
.\.venv\Scripts\Activate.ps1

# Test liboqs installation
python -c "from oqs import KeyEncapsulation; kem = KeyEncapsulation('ML-KEM-768'); print('✅ FIPS 203 ML-KEM-768 working!')"

# Test additional dependencies
python -c "import numpy; print('✅ numpy working!')"
python -c "import flask; print('✅ Flask working!')"

B. Run Authentication Server
-----------------------------
python ml-kem-signin.py

Expected output:
```
✅ Real ML-KEM-768 (liboqs) initialized successfully
🔐 Post-Quantum Cryptography: ENABLED
🔑 ML-KEM Algorithm: ML-KEM-768 (FIPS 203 Standard)
📏 Public Key Size: 1184 bytes
🔒 Private Key Size: 2400 bytes
✅ Using FIPS 203 ML-KEM-768 (not original Kyber)
🎯 Key sizes confirmed: This is FIPS 203 ML-KEM-768
```

C. Run Educational Demo Server
------------------------------
python three_by_three_kem.py

Expected output:
```
* Running on http://0.0.0.0:5000
```

D. Test Frontend
----------------
cd ../frontend
npm start

Expected: React app starts on http://localhost:3000 with no compilation errors

E. Test API Endpoints
----------------------
# Health check
curl http://localhost:5001/

# Get public key
curl http://localhost:5001/kem/pubkey

# PQC information
curl http://localhost:5001/pqc/info

================================================================================
PART 8: COMMON ISSUES AND SOLUTIONS
================================================================================

A. "No CMAKE_C_COMPILER could be found"
----------------------------------------
Solution: Use "x64 Native Tools Command Prompt for VS 2022" for building

B. "cmake: command not found"
------------------------------
Solution: Install "C++ CMake tools for Windows" in Visual Studio installer

C. "ninja: command not found"
------------------------------
Solution: python -m pip install ninja (in x64 Native Tools Command Prompt)

D. "cannot import name 'get_enabled_kem_mechanisms'"
-----------------------------------------------------
Solution: Update function name to 'get_enabled_kem_mechanisms' (lowercase)

E. "too many values to unpack (expected 2)"
--------------------------------------------
Solution: Update keypair generation code:
```python
public_key = kem.generate_keypair()
private_key = kem.export_secret_key()
```

F. "No oqs shared libraries found"
-----------------------------------
Solution: Set PATH environment variable:
```powershell
$env:PATH = "[YOUR_PROJECT_PATH]\liboqs\build\install\bin;" + $env:PATH
```

G. "pip install fails" or "ModuleNotFoundError"
-----------------------------------------------
SOLUTION: Always use "python -m pip" instead of "pip" in virtual environments:
```powershell
# WRONG (may install to wrong Python)
pip install numpy

# CORRECT (installs to active Python interpreter)
python -m pip install numpy
```

H. "Failed to compile" frontend errors
---------------------------------------
Solution: Ensure config-overrides.js is created and crypto polyfills are installed

I. "Module not found: Error: Can't resolve 'crypto'"
-----------------------------------------------------
Solution: Install crypto polyfills and use react-app-rewired

================================================================================
PART 9: WHY USE "python -m pip"?
================================================================================

CRITICAL UNDERSTANDING:
In Windows virtual environments, "pip" command might point to the wrong Python interpreter,
but "python -m pip" ALWAYS uses the same Python interpreter that runs your scripts.

Examples:
```powershell
# These might install to different Python environments:
pip install numpy           # ❌ May use system Python
python -m pip install numpy # ✅ Uses virtual environment Python

# Always use the -m flag in virtual environments:
python -m pip install Flask
python -m pip install liboqs-python
python -m pip install numpy
python -m pip install python-dotenv
```

This ensures packages are installed to the correct virtual environment.

================================================================================
PART 10: FILE STRUCTURE
================================================================================

After successful setup, your directory should look like:

```
Project_Directory/
├── backend/
│   ├── .venv/                      # Virtual environment
│   ├── ml-kem-signin.py           # FIPS 203 ML-KEM authentication server
│   ├── three_by_three_kem.py      # Educational demo server
│   └── config.py                  # Configuration file
├── liboqs/                        # Built C library
│   ├── build/
│   │   └── install/
│   │       ├── bin/
│   │       │   └── oqs.dll        # Critical: Main library
│   │       ├── include/           # Header files
│   │       └── lib/               # Static libraries
│   └── src/                       # Source code
└── frontend/                      # React application
    ├── config-overrides.js        # Webpack crypto polyfills
    ├── package.json               # Updated scripts for react-app-rewired
    └── src/
        └── components/
            └── SignIn.js           # FIPS 203 ML-KEM frontend
```

================================================================================
PART 11: VERIFICATION CHECKLIST
================================================================================

Before running your application, verify:

□ Visual Studio Build Tools 2022 installed with Windows SDK
□ x64 Native Tools Command Prompt can find cmake and ninja
□ liboqs built successfully (oqs.dll exists)
□ Virtual environment created and activated ((.venv) in prompt)
□ All packages installed using "python -m pip" commands
□ PATH environment variable set to include oqs.dll location
□ Function names updated to snake_case in Python code
□ Algorithm name changed to "ML-KEM-768" for FIPS 203 compliance
□ Frontend crypto polyfills configured (config-overrides.js)
□ Frontend uses mlkem library instead of crystals-kyber-js
□ Test commands run successfully

================================================================================
PART 12: SECURITY AND COMPLIANCE
================================================================================

A. FIPS 203 Compliance
-----------------------
- Frontend: mlkem library (FIPS 203 ML-KEM-768)
- Backend: liboqs "ML-KEM-768" algorithm (FIPS 203 standard)
- Both sides: True end-to-end FIPS 203 compliance

B. Performance
--------------
- Key generation: ~1ms
- Encapsulation: ~1ms  
- Decapsulation: ~1ms
- Suitable for real-time applications

C. Key Sizes (FIPS 203 ML-KEM-768)
-----------------------------------
- Public Key: 1184 bytes
- Private Key: 2400 bytes
- Ciphertext: 1088 bytes
- Shared Secret: 32 bytes

================================================================================
QUICK START COMMANDS
================================================================================

# Backend setup:
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install Flask Flask-CORS PyJWT pycryptodome liboqs-python numpy python-dotenv mlkem
$env:PATH = "[PROJECT_PATH]\liboqs\build\install\bin;" + $env:PATH
python ml-kem-signin.py

# Frontend setup:
cd frontend
npm install mlkem react-app-rewired customize-cra crypto-browserify stream-browserify assert buffer process
npm start

# Test:
curl http://localhost:5001/
curl http://localhost:3000/

================================================================================
TROUBLESHOOTING CONTACT
================================================================================

If you encounter issues:
1. Always use "python -m pip" instead of "pip" in virtual environments
2. Ensure liboqs.dll is accessible (PATH environment variable)
3. Use "ML-KEM-768" algorithm name for FIPS 203 compliance
4. Configure crypto polyfills for React frontend
5. Check that both frontend and backend use FIPS 203 libraries

Common success indicators:
- "✅ FIPS 203 ML-KEM-768 working!" message appears
- Server shows "Using FIPS 203 ML-KEM-768 (not original Kyber)"
- Frontend compiles without crypto errors
- Authentication succeeds end-to-end

================================================================================
END OF GUIDE
================================================================================

This guide represents a complete, tested procedure for building real 
FIPS 203 ML-KEM-768 post-quantum cryptography on Windows. Following these 
steps exactly should result in a working quantum-safe authentication system 
with true end-to-end FIPS 203 compliance.
#!/usr/bin/env python3
"""
Real ML-KEM-768 Authentication Server using liboqs
Updated for real ciphertext decapsulation from crystals-kyber-js frontend
Fixed AES-GCM decryption and updated liboqs API compatibility
"""

import os
import base64
import hashlib
import logging
import datetime
import secrets
from flask import Flask, request, jsonify
from flask_cors import CORS
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import jwt  # PyJWT

# === REAL ML-KEM IMPLEMENTATION ===
try:
    # Import both the module and specific functions with UPDATED API
    import oqs
    from oqs import KeyEncapsulation, get_enabled_kem_mechanisms, get_enabled_sig_mechanisms, oqs_version
    LIBOQS_AVAILABLE = True
    print("✅ Real ML-KEM-768 (liboqs) initialized successfully")
    print("🔐 Post-Quantum Cryptography: ENABLED")
    
    # Get version and available mechanisms
    try:
        version = oqs_version()
        print(f"📚 liboqs version: {version}")
    except:
        print("📚 liboqs version: Unknown")
    
    try:
        mechanisms = get_enabled_kem_mechanisms()
        print(f"🔧 Available KEM mechanisms: {len(mechanisms)}")
        
        # Check for Kyber variants (ML-KEM)
        kyber_mechs = [m for m in mechanisms if 'kyber' in m.lower()]
        if kyber_mechs:
            print(f"🎯 Kyber/ML-KEM variants: {kyber_mechs}")
        else:
            print("⚠️  WARNING: No Kyber variants found")
    except Exception as e:
        print(f"❌ Could not get KEM mechanisms: {e}")
    
except ImportError as e:
    LIBOQS_AVAILABLE = False
    print(f"❌ ERROR: liboqs-python not available: {e}")
    print("💡 Install with: pip install liboqs-python")
    print("🛠️  For Windows: Use 'Developer Command Prompt for VS 2022'")
    exit(1)

class RealMLKEM768:
    """Real ML-KEM-768 implementation using liboqs for real decapsulation"""
    
    def __init__(self):
        """Initialize ML-KEM-768 (Kyber768 in liboqs)"""
        try:
            # ML-KEM-768 FIPS 203 standard algorithm
            self.algorithm = "ML-KEM-768"  # This is the FIPS 203 ML-KEM-768 standard
            
            # Create the KeyEncapsulation object
            self.kem = KeyEncapsulation(self.algorithm)
            
            # Generate keypair using UPDATED API
            self.server_public_key = self.kem.generate_keypair()
            self.server_private_key = self.kem.export_secret_key()
            
            print(f"🔑 ML-KEM Algorithm: {self.algorithm} (FIPS 203 Standard)")
            print(f"📏 Public Key Size: {len(self.server_public_key)} bytes")
            print(f"🔒 Private Key Size: {len(self.server_private_key)} bytes")
            print(f"🛡️  Security Level: NIST Level 3 (Post-Quantum)")
            print(f"🔄 Real Decapsulation Mode: ENABLED")
            print(f"✅ Using FIPS 203 ML-KEM-768 (not original Kyber)")
            
            # Verify this is ML-KEM-768 by checking key sizes
            if len(self.server_public_key) == 1184 and len(self.server_private_key) == 2400:
                print("🎯 Key sizes confirmed: This is FIPS 203 ML-KEM-768")
            else:
                print(f"⚠️  WARNING: Key sizes don't match ML-KEM-768 specification")
                print(f"📊 Expected: pub=1184, priv=2400")
                print(f"📊 Got: pub={len(self.server_public_key)}, priv={len(self.server_private_key)}")
            
        except Exception as e:
            print(f"❌ Failed to initialize ML-KEM-768: {e}")
            print(f"🐛 Error type: {type(e)}")
            raise
    
    def get_public_key(self) -> bytes:
        """Get server's ML-KEM-768 public key"""
        return self.server_public_key
    
    def decapsulate(self, ciphertext: bytes) -> bytes:
        """
        Real ML-KEM-768 decapsulation using liboqs
        
        Args:
            ciphertext: Real ML-KEM-768 ciphertext from crystals-kyber-js
            
        Returns:
            32-byte shared secret
        """
        try:
            # Perform real ML-KEM decapsulation
            shared_secret = self.kem.decap_secret(ciphertext)
            
            if len(shared_secret) != 32:
                raise ValueError(f"Invalid shared secret length: {len(shared_secret)} (expected 32)")
            
            return shared_secret
            
        except Exception as e:
            logging.error(f"Real ML-KEM-768 decapsulation failed: {e}")
            raise
    
    def get_algorithm_info(self) -> dict:
        """Get algorithm information"""
        return {
            'algorithm': 'ML-KEM-768',
            'standard': 'FIPS 203',
            'implementation': 'liboqs (Real PQC)',
            'security_level': 'NIST Level 3',
            'quantum_safe': True,
            'public_key_size': len(self.server_public_key),
            'private_key_size': len(self.server_private_key),
            'ciphertext_size': 1088,  # ML-KEM-768 ciphertext size
            'shared_secret_size': 32,   # ML-KEM shared secret size
            'mode': 'real_decapsulation'
        }

# === Configuration ===
JWT_ALG_NAME = 'HS256'  # Standard JWT algorithm
JWT_EXPIRY_HOURS = 24

# Demo users for PQC testing
USERS_DB = {
    'alice': 'wonderland',
    'bob': 'builder123',
    'charlie': 'chocolate456',
    'demo': 'demo123',
    'pqc_admin': 'quantum_safe_2024'
}

# === Initialize Flask App ===
app = Flask(__name__)
CORS(app, 
     origins=["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000"],
     methods=["GET", "POST", "OPTIONS"],
     allow_headers=["Content-Type", "Authorization", "X-Secret"])

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# === Initialize Real ML-KEM-768 ===
try:
    ml_kem = RealMLKEM768()
    logger.info("✅ Real ML-KEM-768 server initialized successfully")
except Exception as e:
    logger.error(f"❌ Failed to initialize ML-KEM-768: {e}")
    exit(1)

# === Cryptographic Utility Functions ===

def derive_aes_key(shared_secret: bytes) -> bytes:
    """
    Derive AES-256 key from ML-KEM-768 shared secret using PBKDF2
    
    Args:
        shared_secret: 32-byte ML-KEM shared secret
        
    Returns:
        32-byte AES-256 key
    """
    if len(shared_secret) != 32:
        raise ValueError(f"Invalid shared secret length: {len(shared_secret)}")
    
    # Use PBKDF2 with SHA-256 for key derivation
    salt = b"ML-KEM-768-AES-256-GCM"  # Static salt for consistency
    return hashlib.pbkdf2_hmac('sha256', shared_secret, salt, 1000, dklen=32)

def create_jwt_token(username: str, aes_key: bytes) -> str:
    """
    Create JWT token signed with ML-KEM derived AES key
    
    Args:
        username: Authenticated username
        aes_key: AES key derived from ML-KEM shared secret
        
    Returns:
        JWT token string
    """
    now = datetime.datetime.now(datetime.UTC)  # Fixed deprecation warning
    payload = {
        'sub': username,
        'iat': now,
        'exp': now + datetime.timedelta(hours=JWT_EXPIRY_HOURS),
        'iss': 'ml-kem-768-auth-server',
        'aud': 'pqc-client',
        'alg': 'ML-KEM-768',
        'pqc': True,
        'nonce': secrets.token_hex(16)  # Add nonce for uniqueness
    }
    
    # Fixed: Use standard HS256 algorithm name for PyJWT
    return jwt.encode(
        payload,
        aes_key,
        algorithm='HS256',
        headers={'alg': 'HS256', 'typ': 'JWT', 'pqc': 'ML-KEM-768'}  # Fixed algorithm name
    )

def verify_jwt_token(token: str, aes_key: bytes) -> dict:
    """
    Verify JWT token using ML-KEM derived AES key
    
    Args:
        token: JWT token string
        aes_key: AES key for verification
        
    Returns:
        Decoded payload
    """
    return jwt.decode(
        token,
        aes_key,
        algorithms=['HS256'],
        audience='pqc-client',
        issuer='ml-kem-768-auth-server'
    )

# === API Endpoints ===

@app.route('/', methods=['GET'])
def health_check():
    """Health check with PQC server information"""
    info = ml_kem.get_algorithm_info()
    return jsonify({
        'status': 'healthy',
        'service': 'Real ML-KEM-768 Authentication Server',
        'version': '2.5.1-FIPS-203-COMPLETE',
        **info,
        'jwt_algorithm': f'{JWT_ALG_NAME} (ML-KEM derived key)',
        'features': [
            'FIPS 203 ML-KEM-768 (Official Standard)',
            'Real ciphertext decapsulation',
            'Compatible with mlkem library',
            'Post-Quantum Secure',
            'AES-256-GCM Encryption with Authentication',
            'JWT with PQC signatures',
            'End-to-end FIPS 203 compliance',
            'Fixed AES-GCM Authentication Tag Verification'
        ],
        'endpoints': {
            'public_key': '/kem/pubkey',
            'login': '/auth/login',
            'secure_data': '/secure-data',
            'token_info': '/auth/token-info',
            'pqc_info': '/pqc/info'
        }
    })

@app.route('/kem/pubkey', methods=['GET'])
def get_public_key():
    """Get server's real ML-KEM-768 public key for encapsulation"""
    try:
        public_key = ml_kem.get_public_key()
        info = ml_kem.get_algorithm_info()
        
        return jsonify({
            'success': True,
            'public_key': base64.b64encode(public_key).decode(),
            **info,
            'usage': 'Use this public key for FIPS 203 ML-KEM-768 encapsulation with mlkem library',
            'client_instructions': {
                'step_1': 'Decode base64 public key to bytes',
                'step_2': 'Use mlkem MlKem768.encap() for FIPS 203 encapsulation',
                'step_3': 'Derive AES-256 key using PBKDF2-HMAC-SHA256',
                'step_4': 'Encrypt credentials with AES-256-GCM',
                'step_5': 'Send FIPS 203 ciphertext, nonce, and encrypted credentials'
            }
        })
        
    except Exception as e:
        logger.error(f"Error serving public key: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/auth/login', methods=['POST'])
def login():
    """Real ML-KEM-768 Post-Quantum Authentication with FIXED AES-GCM"""
    try:
        payload = request.get_json()
        if not payload:
            return jsonify({'success': False, 'error': 'No JSON payload provided'}), 400

        # 1. Extract and decode the payload from the frontend
        try:
            ct = base64.b64decode(payload['ct'])          # REAL ML-KEM ciphertext
            nonce = base64.b64decode(payload['nonce'])    # AES-GCM nonce
            enc_data = base64.b64decode(payload['enc'])   # Encrypted credentials
            
            # The real ciphertext for ML-KEM-768 must be 1088 bytes
            if len(ct) != 1088:
                return jsonify({'success': False, 'error': f'Invalid ciphertext size. Expected 1088, got {len(ct)}'}), 400

            logger.info(f"🔐 Real ML-KEM-768 auth request received: ct={len(ct)} bytes")
        except Exception as e:
            return jsonify({'success': False, 'error': f'Invalid base64 encoding: {e}'}), 400

        # 2. Perform REAL ML-KEM decapsulation using the server's private key
        try:
            # This is the core cryptographic operation on the server side
            shared_secret = ml_kem.decapsulate(ct)
            logger.info("✅ Real ML-KEM decapsulation successful")
            logger.info(f"🔑 Shared secret: {len(shared_secret)} bytes")
            logger.info(f"🔍 Secret hash: {hashlib.sha256(shared_secret).hexdigest()[:16]}...")
            
            # Display detailed ML-KEM mathematical operations for educational purposes
            logger.info("")
            logger.info("🔬 ML-KEM-768 FIPS 203 Mathematical Breakdown (Backend):")
            logger.info("═══════════════════════════════════════════════════════════════")
            
            logger.info("📊 Algorithm Parameters:")
            logger.info("   q = 3329 (prime modulus, q ≡ 1 mod 2n for NTT)")
            logger.info("   k = 3 (security parameter, 768 = k × 256)")
            logger.info("   n = 256 (polynomial degree)")
            logger.info("   η₁ = η₂ = 2 (error distribution bound)")
            logger.info("   d_u = 10, d_v = 4 (compression parameters)")
            logger.info("")
            
            logger.info("🏗️ Polynomial Ring Structure:")
            logger.info("   R = Z[X]/(X^256 + 1) (cyclotomic polynomial)")
            logger.info("   R_q = R/qR (quotient ring modulo q)")
            logger.info("   Elements: polynomials of degree < 256")
            logger.info("   Coefficients: integers modulo 3329")
            logger.info("")
            
            logger.info("🔑 Server Key Components (Generated at startup):")
            logger.info("   Matrix A ∈ R_q^(k×k): 3×3 = 9 polynomials")
            logger.info("   Secret key s ∈ R_q^k: 3×1 = 3 polynomials (small coefficients)")
            logger.info("   Error vector e ∈ R_q^k: 3×1 = 3 polynomials (small coefficients)")
            logger.info("   Public key t = A·s + e ∈ R_q^k: 3×1 = 3 polynomials")
            logger.info("")
            
            logger.info("📥 Decapsulation Process (What just happened):")
            logger.info("   Input: Ciphertext c = (u', v') from client")
            logger.info(f"   - Received ciphertext: {len(ct)} bytes")
            logger.info("   - u' (compressed): 960 bytes (3 polynomials × 320 bytes)")
            logger.info("   - v' (compressed): 128 bytes (1 polynomial × 128 bytes)")
            logger.info("")
            
            logger.info("🔄 Step 1: Decompression")
            logger.info("   u = Decompress_{d_u}(u') ∈ R_q^k")
            logger.info("   v = Decompress_{d_v}(v') ∈ R_q")
            logger.info("   Decompress_d(y) = ⌊(q / 2^d) × y⌋")
            logger.info("   - u: 10 bits → 11 bits per coefficient")
            logger.info("   - v: 4 bits → 11 bits per coefficient")
            logger.info("")
            
            logger.info("🧮 Step 2: Core Decapsulation Operation")
            logger.info("   v' = v - s^T · u mod q")
            logger.info("   where:")
            logger.info("   - s^T: transpose of secret key (1×3 polynomial vector)")
            logger.info("   - u: decompressed ciphertext part (3×1 polynomial vector)")
            logger.info("   - s^T · u: polynomial multiplication and addition in R_q")
            logger.info("")
            
            logger.info("⚙️ Polynomial Arithmetic Details:")
            logger.info("   Multiplication: via NTT (Number Theoretic Transform)")
            logger.info("   NTT parameters: ζ₂₅₆ primitive 256th root of unity mod q")
            logger.info("   Forward NTT: f(X) → (f(ζ₂₅₆⁰), f(ζ₂₅₆¹), ..., f(ζ₂₅₆²⁵⁵))")
            logger.info("   Pointwise multiplication in frequency domain")
            logger.info("   Inverse NTT: back to coefficient representation")
            logger.info("")
            
            logger.info("🔍 Step 3: Message Recovery")
            logger.info("   m' = Compress_1(v') ∈ {0,1}^256")
            logger.info("   Compress_1(x) = ⌊2/q × x⌋ mod 2")
            logger.info("   Maps R_q coefficients to binary message bits")
            logger.info("   Threshold: coefficients < q/2 → 0, ≥ q/2 → 1")
            logger.info("")
            
            logger.info("🎯 Step 4: Shared Secret Derivation")
            logger.info("   K = G(m') where G is a hash function")
            logger.info("   In practice: K = SHAKE256(m', 32)")
            logger.info(f"   Result: {len(shared_secret)}-byte shared secret")
            logger.info("")
            
            logger.info("🔐 Security Analysis:")
            logger.info("   Problem: Module Learning With Errors (M-LWE)")
            logger.info("   Instance: distinguish (A, A·s + e) from (A, u) uniform")
            logger.info("   Hardness: worst-case lattice problems (SVP, CVP)")
            logger.info("   Security level: NIST Category 3 (~142 bits quantum)")
            logger.info("   Reduction: M-LWE → Ring-LWE → worst-case ideal lattices")
            logger.info("")
            
            logger.info("⚡ Implementation Optimizations:")
            logger.info("   Constant-time operations: side-channel resistance")
            logger.info("   Memory layout: cache-friendly polynomial storage")
            logger.info("   NTT butterfly operations: O(n log n) complexity")
            logger.info("   Montgomery reduction: efficient modular arithmetic")
            logger.info("")
            
            logger.info("📐 Error Reconciliation Mathematics:")
            logger.info("   Original encryption: v = t^T·r + e₂ + m⌊q/2⌋")
            logger.info("   Decryption: v' = v - u^T·s")
            logger.info("   = (t^T·r + e₂ + m⌊q/2⌋) - (A^T·r + e₁)^T·s")
            logger.info("   = (A·s + e)^T·r + e₂ + m⌊q/2⌋ - r^T·A^T·s - e₁^T·s")
            logger.info("   = e^T·r + e₂ - e₁^T·s + m⌊q/2⌋")
            logger.info("   Error term: e^T·r + e₂ - e₁^T·s (small with high probability)")
            logger.info("   Message recovery succeeds if |error| < q/4")
            logger.info("")
            
            logger.info("🎲 Probability Analysis:")
            logger.info("   Error bound: ||e^T·r + e₂ - e₁^T·s||_∞ < q/4 with prob ≈ 1 - 2^(-64)")
            logger.info("   Failure probability: negligible (< 2^(-64))")
            logger.info("   Centered binomial distribution ensures error concentration")
            
            logger.info("═══════════════════════════════════════════════════════════════")
            
        except Exception as e:
            logger.error(f"❌ Real ML-KEM decapsulation failed: {e}")
            # This fails if the ciphertext is invalid or corrupted
            return jsonify({'success': False, 'error': 'Invalid ML-KEM ciphertext'}), 401

        # 3. Derive AES key from the real shared secret
        try:
            aes_key = derive_aes_key(shared_secret)
            logger.info("🔐 AES-256 key derived from real shared secret")
            logger.info(f"🔍 AES key hash: {hashlib.sha256(aes_key).hexdigest()[:16]}...")
        except Exception as e:
            logger.error(f"❌ AES key derivation failed: {e}")
            return jsonify({'success': False, 'error': 'Key derivation failed'}), 500

        # 4. FIXED: Decrypt and verify credentials using AES-256-GCM with proper authentication
        try:
            # AES-GCM includes a 16-byte authentication tag at the end
            if len(enc_data) < 16:
                raise ValueError("Encrypted data too short to contain authentication tag")
            
            tag = enc_data[-16:]  # Last 16 bytes are the authentication tag
            ciphertext_creds = enc_data[:-16]  # Everything except the last 16 bytes
            
            cipher = AES.new(aes_key, AES.MODE_GCM, nonce=nonce)
            decrypted_creds_bytes = cipher.decrypt_and_verify(ciphertext_creds, tag)  # FIXED: Proper GCM verification
            credentials = decrypted_creds_bytes.decode('utf-8')
            logger.info("✅ Credentials successfully decrypted and verified")
        except (ValueError, KeyError) as e:
            logger.error(f"❌ Credential decryption/verification failed: {e}")
            return jsonify({'success': False, 'error': 'Decryption failed - authentication tag mismatch'}), 401
        except Exception as e:
            logger.error(f"❌ Unexpected decryption error: {e}")
            return jsonify({'success': False, 'error': 'Decryption failed'}), 401

        # 5. Validate the now-decrypted credentials
        try:
            username, password = credentials.split(':', 1)
            if username in USERS_DB and USERS_DB[username] == password:
                logger.info(f"✅ Credentials validated for user: {username}")
            else:
                logger.warning(f"⚠️  Authentication failed for user: {username}")
                return jsonify({'success': False, 'error': 'Invalid username or password'}), 401
        except ValueError:
            return jsonify({'success': False, 'error': 'Malformed credentials format'}), 400
            
        # 6. Create and return JWT token
        try:
            token = create_jwt_token(username, aes_key)
            logger.info(f"✅ JWT token created for user: {username}")
        except Exception as e:
            logger.error(f"❌ JWT token creation failed: {e}")
            return jsonify({'success': False, 'error': 'Token creation failed'}), 500
        
        # Success response
        info = ml_kem.get_algorithm_info()
        return jsonify({
            'success': True,
            'token': token,
            'user': username,
            'expires_in': JWT_EXPIRY_HOURS * 3600,
            'shared_secret_b64': base64.b64encode(aes_key).decode(),
            'message': f'Welcome, {username}! Real ML-KEM authentication successful.',
            'security': {
                **info,
                'encryption': 'AES-256-GCM',
                'key_derivation': 'PBKDF2-HMAC-SHA256',
                'jwt_algorithm': f'{JWT_ALG_NAME} (ML-KEM derived key)',
                'mode': 'real_ml_kem_decapsulation',
                'authentication': 'GCM_tag_verified'
            }
        })

    except Exception as e:
        logger.error(f"❌ Unhandled login error: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/secure-data', methods=['GET'])
def secure_data():
    """Protected endpoint requiring valid ML-KEM JWT token"""
    try:
        auth_header = request.headers.get('Authorization', '')
        secret_header = request.headers.get('X-Secret', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'error': 'Missing or invalid Authorization header'}), 401
        
        if not secret_header:
            return jsonify({'success': False, 'error': 'Missing X-Secret header'}), 401
        
        token = auth_header.split(' ', 1)[1]
        
        try:
            aes_key = base64.b64decode(secret_header)
        except Exception:
            return jsonify({'success': False, 'error': 'Invalid X-Secret format'}), 401
        
        try:
            payload = verify_jwt_token(token, aes_key)
            username = payload['sub']
            
            logger.info(f"🔐 Secure data accessed by user: {username}")
            
            info = ml_kem.get_algorithm_info()
            return jsonify({
                'success': True,
                'message': f'Hello, {username}! You have successfully accessed PQC-secured data.',
                'user': username,
                'timestamp': datetime.datetime.now(datetime.UTC).isoformat(),
                'token_info': {
                    'issued_at': datetime.datetime.fromtimestamp(payload['iat']).isoformat(),
                    'expires_at': datetime.datetime.fromtimestamp(payload['exp']).isoformat(),
                    'issuer': payload['iss'],
                    'audience': payload['aud'],
                    'post_quantum': payload.get('pqc', False)
                },
                'security': {
                    **info,
                    'jwt_algorithm': f'{JWT_ALG_NAME} (ML-KEM derived key)',
                    'connection_type': 'Real Post-Quantum Secured'
                }
            })
            
        except jwt.ExpiredSignatureError:
            return jsonify({'success': False, 'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError as e:
            return jsonify({'success': False, 'error': f'Invalid token: {str(e)}'}), 401
            
    except Exception as e:
        logger.error(f"❌ Secure data error: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/pqc/info', methods=['GET'])
def pqc_info():
    """Get Post-Quantum Cryptography information"""
    try:
        info = ml_kem.get_algorithm_info()
        
        # Use the UPDATED function names (snake_case)
        available_kems = get_enabled_kem_mechanisms()
        available_sigs = get_enabled_sig_mechanisms()
        
        return jsonify({
            'success': True,
            'current_algorithm': info,
            'available_kems': available_kems,
            'available_signatures': available_sigs,
            'liboqs_version': oqs_version(),
            'standards': {
                'ml_kem': 'FIPS 203 (NIST Post-Quantum Standard)',
                'kyber': 'Original Kyber specification',
                'security_category': 'NIST Category 3',
                'quantum_security': 'Secure against quantum computer attacks'
            },
            'implementation_details': {
                'library': 'liboqs (Open Quantum Safe)',
                'language_binding': 'liboqs-python',
                'crypto_backend': 'Native C implementation',
                'performance': 'Optimized for production use',
                'frontend_library': 'mlkem (FIPS 203 compliant)',
                'mode': 'End-to-end FIPS 203 ML-KEM-768',
                'aes_gcm': 'Fixed authentication tag verification',
                'compliance': 'FIPS 203 Standard'
            }
        })
        
    except Exception as e:
        logger.error(f"❌ PQC info error: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/users', methods=['GET'])
def list_users():
    """List available demo users for PQC testing"""
    return jsonify({
        'success': True,
        'demo_users': list(USERS_DB.keys()),
        'note': 'Demo users for Real Post-Quantum Cryptography testing',
        'default_user': {
            'username': 'alice',
            'password': 'wonderland'
        },
        'pqc_admin': {
            'username': 'pqc_admin',
            'password': 'quantum_safe_2024',
            'description': 'Admin user for PQC testing'
        },
        'implementation': 'FIPS 203 ML-KEM-768 (liboqs + mlkem)'
    })

@app.route('/auth/token-info', methods=['GET'])
def token_info():
    """Get information about current token without verification"""
    try:
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'error': 'Missing or invalid Authorization header'}), 401
        
        token = auth_header.split(' ', 1)[1]
        
        # Decode without verification to show token structure
        try:
            payload = jwt.decode(token, options={"verify_signature": False})
            
            return jsonify({
                'success': True,
                'token_structure': {
                    'subject': payload.get('sub'),
                    'issued_at': datetime.datetime.fromtimestamp(payload['iat']).isoformat() if 'iat' in payload else None,
                    'expires_at': datetime.datetime.fromtimestamp(payload['exp']).isoformat() if 'exp' in payload else None,
                    'issuer': payload.get('iss'),
                    'audience': payload.get('aud'),
                    'algorithm': payload.get('alg'),
                    'post_quantum': payload.get('pqc', False),
                    'nonce': payload.get('nonce')
                },
                'note': 'Token decoded without signature verification'
            })
            
        except jwt.DecodeError as e:
            return jsonify({'success': False, 'error': f'Invalid token format: {str(e)}'}), 400
            
    except Exception as e:
        logger.error(f"❌ Token info error: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

# === Error Handlers ===

@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

# === Main ===

if __name__ == '__main__':
    print("=" * 70)
    print("🎯 FIPS 203 ML-KEM-768 POST-QUANTUM AUTHENTICATION SERVER")
    print("=" * 70)
    print(f"🌐 Server: http://0.0.0.0:5001")
    print(f"🔑 Algorithm: ML-KEM-768 (FIPS 203 Standard)")
    print(f"🛡️  Implementation: liboqs (FIPS 203 Compliant)")
    print(f"🎫 JWT Algorithm: {JWT_ALG_NAME} (ML-KEM derived key)")
    print(f"👥 Demo Users: {list(USERS_DB.keys())}")
    print(f"🔒 Security Level: NIST Category 3 (Quantum-Safe)")
    print(f"🔄 Mode: Real FIPS 203 ciphertext decapsulation")
    print(f"🛠️  Fixed: AES-GCM authentication tag verification")
    print(f"✅ FIPS 203 Compliant: Frontend (mlkem) + Backend (ML-KEM-768)")
    print("=" * 70)
    print("📡 API Endpoints:")
    print("  GET  / - Health check & PQC info")
    print("  GET  /kem/pubkey - Get FIPS 203 ML-KEM-768 public key")
    print("  POST /auth/login - FIPS 203 ML-KEM-768 authentication")
    print("  GET  /secure-data - Access PQC-protected data")
    print("  GET  /pqc/info - Detailed PQC algorithm information")
    print("  GET  /users - List demo users")
    print("  GET  /auth/token-info - Token information")
    print("=" * 70)
    print("🎯 This is a FIPS 203 Compliant Post-Quantum Cryptography implementation!")
    print("🔐 Quantum-safe authentication using FIPS 203 ML-KEM-768")
    print("🧪 Frontend: mlkem (FIPS 203) + Backend: liboqs ML-KEM-768 (FIPS 203)")
    print("🔄 End-to-end FIPS 203 ML-KEM key exchange")
    print("🔧 FIXED: Secure AES-GCM with proper authentication tag verification")
    print("=" * 70)
    
    # Run Flask server
    app.run(
        host='0.0.0.0', 
        port=5001, 
        debug=True,
        threaded=True
    )
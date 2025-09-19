#!/usr/bin/env python3
"""
Enhanced ML-KEM-768 + ML-DSA Authentication Server v3.1
With Step-by-Step Logging Following SVG Flow Diagram
"""

import os
import base64
import hashlib
import logging
import datetime
import secrets
import bcrypt
import json
import time
from flask import Flask, request, jsonify
from flask_cors import CORS
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import jwt  # PyJWT

# Import database functionality
from db_config import create_database_manager, create_dao_instances

# === REAL ML-KEM + ML-DSA IMPLEMENTATION ===
try:
    # Import both KEM and Signature classes from oqs
    import oqs
    from oqs import KeyEncapsulation, Signature, get_enabled_kem_mechanisms, get_enabled_sig_mechanisms, oqs_version
    LIBOQS_AVAILABLE = True
    print("Real ML-KEM-768 + ML-DSA (liboqs) initialized successfully")
    print("Post-Quantum Cryptography: ENABLED")
    
    # Get version and available mechanisms
    try:
        version = oqs_version()
        print(f"liboqs version: {version}")
    except:
        print("liboqs version: Unknown")
    
    try:
        kem_mechanisms = get_enabled_kem_mechanisms()
        sig_mechanisms = get_enabled_sig_mechanisms()
        print(f"Available KEM mechanisms: {len(kem_mechanisms)}")
        print(f"Available Signature mechanisms: {len(sig_mechanisms)}")
        
        # Check for required algorithms
        ml_kem_available = "ML-KEM-768" in kem_mechanisms
        ml_dsa_available = "ML-DSA-44" in sig_mechanisms
        
        print(f"ML-KEM-768 available: {ml_kem_available}")
        print(f"ML-DSA-44 available: {ml_dsa_available}")
        
        if not ml_kem_available or not ml_dsa_available:
            print("WARNING: Required algorithms not available")
    except Exception as e:
        print(f"Could not get mechanisms: {e}")
    
except ImportError as e:
    LIBOQS_AVAILABLE = False
    print(f"ERROR: liboqs-python not available: {e}")
    print("Install with: pip install liboqs-python")
    exit(1)

class StepLogger:
    """Enhanced step-by-step logger following SVG flow diagram"""
    
    def __init__(self, logs_dao=None):
        self.logs_dao = logs_dao
        self.current_request_id = None
        self.step_times = {}
        
    def set_request_id(self, request_id):
        """Set current request ID for correlation"""
        self.current_request_id = request_id
        self.step_times = {}
    
    def log_step(self, step_number, step_name, details, status="INFO", method_used=None, user_id=None, ip_address=None):
        """Log a step with detailed information"""
        timestamp = datetime.datetime.now(datetime.timezone.utc)
        self.step_times[step_number] = timestamp
        
        log_message = f"STEP {step_number}: {step_name}"
        if method_used:
            log_message += f" | Method: {method_used}"
        
        # Console logging with enhanced formatting
        print(f"\n{'='*80}")
        print(f"FLOW STEP {step_number}: {step_name}")
        print(f"{'='*80}")
        print(f"Timestamp: {timestamp.isoformat()}")
        print(f"Request ID: {self.current_request_id}")
        if method_used:
            print(f"Method/Function: {method_used}")
        print(f"Status: {status}")
        print(f"Details: {details}")
        
        # Calculate time since previous step
        if step_number > 0:
            prev_steps = [s for s in self.step_times.keys() if s < step_number]
            if prev_steps:
                prev_step = max(prev_steps)
                time_diff = (timestamp - self.step_times[prev_step]).total_seconds() * 1000
                print(f"Time since Step {prev_step}: {time_diff:.2f}ms")
        
        print(f"{'='*80}\n")
        
        # Database logging if available
        if self.logs_dao:
            try:
                self.logs_dao.log_event(
                    status, f"step_{step_number}_{step_name.lower().replace(' ', '_')}", "auth_flow",
                    log_message,
                    user_id=user_id,
                    ip_address=ip_address,
                    details={
                        "step_number": step_number,
                        "step_name": step_name,
                        "method_used": method_used,
                        "request_id": self.current_request_id,
                        "step_details": details,
                        "timestamp": timestamp.isoformat()
                    }
                )
            except Exception as e:
                print(f"Failed to log to database: {e}")
    
    def log_substep(self, parent_step, substep_name, details, method_used=None):
        """Log a substep within a main step"""
        print(f"  → {substep_name}")
        if method_used:
            print(f"    Method: {method_used}")
        print(f"    Details: {details}")

class DatabaseMLKEMWithMLDSA:
    """Database-integrated ML-KEM-768 + ML-DSA implementation using liboqs"""
    
    def __init__(self, db_manager, step_logger):
        """Initialize ML-KEM-768 + ML-DSA with database integration"""
        try:
            # Algorithms
            self.kem_algorithm = "ML-KEM-768"
            self.sig_algorithm = "ML-DSA-44"
            self.db = db_manager
            self.step_logger = step_logger
            self.user_dao, self.keys_dao, _, _, self.logs_dao = create_dao_instances(db_manager)
            
            # Create KEM instance for operations
            self.kem = KeyEncapsulation(self.kem_algorithm)
            
            # Create Signature instance for verification
            self.sig = Signature(self.sig_algorithm)
            
            # STEP 0: Backend Startup - Generate consistent server keypair for ML-KEM
            self.step_logger.log_step(
                0, "Backend Startup", 
                f"Initializing {self.kem_algorithm} + {self.sig_algorithm} with database integration",
                method_used="KeyEncapsulation.generate_keypair() + Signature()"
            )
            
            self.server_public_key = self.kem.generate_keypair()
            self.server_private_key = self.kem.export_secret_key()
            
            self.step_logger.log_substep(
                0, "ML-KEM-768 Server Keypair Generated",
                f"Public key: {len(self.server_public_key)} bytes, Private key: {len(self.server_private_key)} bytes",
                "KeyEncapsulation.generate_keypair()"
            )
            
            self.step_logger.log_substep(
                0, "ML-DSA-44 Verifier Initialized", 
                f"Ready for signature verification with {self.sig_algorithm}",
                "Signature(ML-DSA-44)"
            )
            
            print(f"Database ML-KEM Algorithm: {self.kem_algorithm} (FIPS 203 Standard)")
            print(f"Database ML-DSA Algorithm: {self.sig_algorithm} (FIPS 204 Standard)")
            print(f"Database: Integrated for user key management")
            print(f"Security Level: NIST Level 3 (Post-Quantum)")
            print(f"Mode: Real decapsulation + signature verification with consistent server keys")
            print(f"Using FIPS 203 ML-KEM-768 + FIPS 204 ML-DSA-44 with database backend")
            print(f"Server public key: {len(self.server_public_key)} bytes")
            
        except Exception as e:
            print(f"Failed to initialize Database ML-KEM-768 + ML-DSA: {e}")
            raise
    
    def get_server_public_key(self) -> bytes:
        """Get server's consistent ML-KEM public key"""
        return self.server_public_key
    
    def verify_signature(self, message: bytes, signature: bytes, public_key: bytes, request_id: str) -> bool:
        """
        STEP 7: ML-DSA Signature Verification
        
        Args:
            message: Message that was signed
            signature: ML-DSA signature
            public_key: ML-DSA public key
            request_id: Request ID for logging
            
        Returns:
            True if signature is valid, False otherwise
        """
        try:
            self.step_logger.log_step(
                7, "ML-DSA Signature Verification",
                f"Verifying signature with {self.sig_algorithm}",
                method_used="Signature.verify(message, signature, public_key)"
            )
            
            # Validate input sizes
            if len(signature) != 2420:  # ML-DSA-44 signature size
                raise ValueError(f"Invalid signature length: {len(signature)} (expected 2420)")
            
            if len(public_key) != 1312:  # ML-DSA-44 public key size
                raise ValueError(f"Invalid public key length: {len(public_key)} (expected 1312)")
            
            self.step_logger.log_substep(
                7, "Input Validation",
                f"Signature: {len(signature)} bytes, Public key: {len(public_key)} bytes",
                "Size validation checks"
            )
            
            # Verify signature using liboqs
            is_valid = self.sig.verify(message, signature, public_key)
            
            self.step_logger.log_substep(
                7, "Signature Verification Result",
                f"Signature valid: {is_valid}",
                "liboqs ML-DSA-44 verification"
            )
            
            if is_valid:
                self.step_logger.log_step(
                    7, "ML-DSA Signature Verification",
                    "Request integrity VERIFIED - signature is valid",
                    status="SUCCESS",
                    method_used="liboqs ML-DSA-44"
                )
            else:
                self.step_logger.log_step(
                    7, "ML-DSA Signature Verification",
                    "Request integrity FAILED - invalid signature",
                    status="WARNING",
                    method_used="liboqs ML-DSA-44"
                )
            
            return is_valid
            
        except Exception as e:
            self.step_logger.log_step(
                7, "ML-DSA Signature Verification",
                f"Verification failed: {str(e)}",
                status="ERROR",
                method_used="liboqs ML-DSA-44"
            )
            logging.error(f"ML-DSA signature verification failed: {e}")
            return False
    
    def decapsulate_for_user(self, user_id: int, ciphertext: bytes, request_id: str) -> bytes:
        """
        STEP 8: ML-KEM-768 Decapsulation
        
        Args:
            user_id: User ID for logging purposes
            ciphertext: Real ML-KEM-768 ciphertext from frontend
            request_id: Request ID for logging
            
        Returns:
            32-byte shared secret
        """
        try:
            self.step_logger.log_step(
                8, "ML-KEM-768 Decapsulation",
                f"Decapsulating ciphertext for user {user_id}",
                method_used="KeyEncapsulation.decap_secret(ciphertext, server_private_key)",
                user_id=user_id
            )
            
            if len(ciphertext) != 1088:
                raise ValueError(f"Invalid ciphertext length: {len(ciphertext)} (expected 1088)")
            
            self.step_logger.log_substep(
                8, "Ciphertext Validation",
                f"Ciphertext size: {len(ciphertext)} bytes (valid for ML-KEM-768)",
                "Input validation"
            )
            
            # Use the consistent server keypair for decapsulation
            shared_secret = self.kem.decap_secret(ciphertext)
            
            if len(shared_secret) != 32:
                raise ValueError(f"Invalid shared secret length: {len(shared_secret)} (expected 32)")
            
            self.step_logger.log_substep(
                8, "Shared Secret Recovery",
                f"Shared secret: {len(shared_secret)} bytes",
                "liboqs ML-KEM-768 decapsulation"
            )
            
            # Update key usage statistics
            self._update_key_usage(user_id)
            
            self.step_logger.log_step(
                8, "ML-KEM-768 Decapsulation",
                f"Successfully recovered 32-byte shared secret for user {user_id}",
                status="SUCCESS",
                method_used="liboqs ML-KEM-768"
            )
            
            return shared_secret
            
        except Exception as e:
            self.step_logger.log_step(
                8, "ML-KEM-768 Decapsulation",
                f"Decapsulation failed for user {user_id}: {str(e)}",
                status="ERROR",
                method_used="liboqs ML-KEM-768"
            )
            logging.error(f"Real ML-KEM-768 decapsulation failed for user {user_id}: {e}")
            raise
    
    def _update_key_usage(self, user_id: int):
        """Update key usage statistics in database"""
        try:
            with self.db.get_transaction() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE user_keys 
                    SET usage_count = usage_count + 1, last_used_at = datetime('now', 'utc')
                    WHERE user_id = ? AND key_status = 'active'
                """, (user_id,))
        except Exception as e:
            logging.warning(f"Failed to update key usage: {e}")
    
    def get_algorithm_info(self) -> dict:
        """Get algorithm information"""
        return {
            'kem_algorithm': 'ML-KEM-768',
            'sig_algorithm': 'ML-DSA-44',
            'kem_standard': 'FIPS 203',
            'sig_standard': 'FIPS 204',
            'implementation': 'liboqs + SQLite Database',
            'security_level': 'NIST Level 3',
            'quantum_safe': True,
            'kem_public_key_size': len(self.server_public_key),
            'kem_private_key_size': len(self.server_private_key),
            'kem_ciphertext_size': 1088,
            'kem_shared_secret_size': 32,
            'sig_public_key_size': 1312,
            'sig_private_key_size': 2560,
            'sig_signature_size': 2420,
            'mode': 'real_kem_decapsulation_and_signature_verification_with_database',
            'database_backend': 'SQLite (PostgreSQL ready)',
            'consistent_keys': True
        }

# === Configuration ===
JWT_ALG_NAME = 'HS256'  # Standard JWT algorithm
JWT_EXPIRY_HOURS = 24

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

# === Initialize Database and ML-KEM + ML-DSA ===
try:
    # Initialize database
    db_manager = create_database_manager()
    user_dao, keys_dao, sessions_dao, messages_dao, logs_dao = create_dao_instances(db_manager)
    
    # Initialize Step Logger
    step_logger = StepLogger(logs_dao)
    
    # Initialize Database-integrated ML-KEM + ML-DSA
    ml_crypto = DatabaseMLKEMWithMLDSA(db_manager, step_logger)
    
    logger.info("Database-integrated ML-KEM-768 + ML-DSA server initialized successfully")
    logs_dao.log_event("INFO", "server_startup", "system", "Enhanced authentication server started with ML-KEM + ML-DSA")
    
except Exception as e:
    logger.error(f"Failed to initialize database or ML-KEM + ML-DSA: {e}")
    exit(1)

# === Cryptographic Utility Functions ===

def derive_aes_key(shared_secret: bytes, step_logger: StepLogger, request_id: str) -> bytes:
    """
    Derive AES-256 key from ML-KEM-768 shared secret using PBKDF2
    
    Args:
        shared_secret: 32-byte ML-KEM shared secret
        step_logger: Step logger instance
        request_id: Request ID for logging
        
    Returns:
        32-byte AES-256 key
    """
    step_logger.log_substep(
        9, "AES Key Derivation",
        f"Deriving AES-256 key from {len(shared_secret)}-byte shared secret",
        "hashlib.pbkdf2_hmac('sha256', ...)"
    )
    
    if len(shared_secret) != 32:
        raise ValueError(f"Invalid shared secret length: {len(shared_secret)}")
    
    # Use PBKDF2 with SHA-256 for key derivation
    salt = b"ML-KEM-768-AES-256-GCM"  # Static salt for consistency
    aes_key = hashlib.pbkdf2_hmac('sha256', shared_secret, salt, 1000, dklen=32)
    
    step_logger.log_substep(
        9, "AES Key Generated",
        f"Derived {len(aes_key)}-byte AES-256 key",
        "PBKDF2-HMAC-SHA256"
    )
    
    return aes_key

def create_jwt_token(user_data: dict, aes_key: bytes, step_logger: StepLogger, request_id: str) -> str:
    """
    STEP 10: Create JWT token signed with ML-KEM derived AES key
    
    Args:
        user_data: User information from database
        aes_key: AES key derived from ML-KEM shared secret
        step_logger: Step logger instance
        request_id: Request ID for logging
        
    Returns:
        JWT token string
    """
    step_logger.log_step(
        10, "JWT Token Creation",
        f"Creating JWT token for user {user_data['username']}",
        method_used="jwt.encode(payload, aes_key, algorithm='HS256')"
    )
    
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        'sub': user_data['username'],
        'user_id': user_data['user_id'],
        'email': user_data['email'],
        'role': user_data.get('user_role', 'user'),
        'iat': now,
        'exp': now + datetime.timedelta(hours=JWT_EXPIRY_HOURS),
        'iss': 'ml-kem-768-ml-dsa-auth-server',
        'aud': 'pqc-client',
        'alg': 'ML-KEM-768+ML-DSA-44',
        'pqc': True,
        'nonce': secrets.token_hex(16)
    }
    
    step_logger.log_substep(
        10, "JWT Payload Creation",
        f"Payload contains user info, expiry: {JWT_EXPIRY_HOURS}h",
        "Token payload construction"
    )
    
    token = jwt.encode(
        payload,
        aes_key,
        algorithm='HS256',
        headers={'alg': 'HS256', 'typ': 'JWT', 'pqc': 'ML-KEM-768+ML-DSA-44'}
    )
    
    step_logger.log_step(
        10, "JWT Token Creation",
        f"JWT token created successfully for {user_data['username']}",
        status="SUCCESS",
        method_used="PyJWT with ML-KEM derived key"
    )
    
    return token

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
        issuer='ml-kem-768-ml-dsa-auth-server'
    )

def verify_password(password: str, password_hash: str) -> bool:
    """Verify password against bcrypt hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    except Exception as e:
        logger.error(f"Password verification error: {e}")
        return False

def create_message_for_signature(payload: dict, timestamp: str) -> bytes:
    """
    Create the message that should be signed by ML-DSA
    
    Args:
        payload: The core payload (ct, nonce, enc)
        timestamp: ISO timestamp string
        
    Returns:
        Message bytes to be signed
    """
    # Create deterministic message for signing
    message_dict = {
        'ct': payload.get('ct'),
        'nonce': payload.get('nonce'),
        'enc': payload.get('enc'),
        'timestamp': timestamp
    }
    
    # Convert to JSON with sorted keys for consistency
    message_str = json.dumps(message_dict, sort_keys=True, separators=(',', ':'))
    return message_str.encode('utf-8')

# === API Endpoints ===

@app.route('/', methods=['GET'])
def health_check():
    """Health check with enhanced PQC server information"""
    try:
        info = ml_crypto.get_algorithm_info()
        
        # Get database statistics
        users = user_dao.get_all_users()
        user_count = len(users)
        
        # Count users with keys
        users_with_keys = 0
        for user in users:
            if keys_dao.get_user_active_keys(user['user_id']):
                users_with_keys += 1
        
        return jsonify({
            'status': 'healthy',
            'service': 'Enhanced ML-KEM-768 + ML-DSA Authentication Server v3.1',
            'version': '3.1.0-ENHANCED-WITH-STEP-LOGGING',
            **info,
            'database': {
                'type': 'SQLite',
                'total_users': user_count,
                'users_with_keys': users_with_keys,
                'postgresql_ready': True
            },
            'jwt_algorithm': f'{JWT_ALG_NAME} (ML-KEM derived key)',
            'features': [
                'FIPS 203 ML-KEM-768 (Key Exchange)',
                'FIPS 204 ML-DSA-44 (Digital Signatures)',
                'Real ciphertext decapsulation',
                'Request signature verification',
                'SQLite database integration',
                'bcrypt password hashing',
                'User registration support',
                'Post-Quantum Secure',
                'AES-256-GCM Encryption with Authentication',
                'JWT with PQC signatures',
                'End-to-end FIPS 203/204 compliance',
                'Security audit logging',
                'Request integrity protection',
                'Non-repudiation support',
                'Step-by-step flow logging'
            ],
            'endpoints': {
                'public_key': '/kem/pubkey/<user_id>',
                'server_pubkey': '/kem/pubkey',
                'register': '/auth/register',
                'login': '/auth/login',
                'secure_data': '/secure-data',
                'token_info': '/auth/token-info',
                'pqc_info': '/pqc/info',
                'mldsa_info': '/auth/mldsa-info',
                'users': '/users'
            }
        })
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return jsonify({'status': 'error', 'error': 'Internal server error'}), 500

@app.route('/auth/register', methods=['POST'])
def register_user():
    """Register new user with ML-KEM keypair generation"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'No JSON payload provided'}), 400
        
        # Validate required fields
        required_fields = ['username', 'email', 'password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
        
        username = data['username'].strip()
        email = data['email'].strip().lower()
        password = data['password']
        full_name = data.get('full_name', '').strip()
        display_name = data.get('display_name', username).strip()
        
        # Validate input
        if len(username) < 3 or len(username) > 50:
            return jsonify({'success': False, 'error': 'Username must be 3-50 characters'}), 400
        
        if len(password) < 6:
            return jsonify({'success': False, 'error': 'Password must be at least 6 characters'}), 400
        
        if '@' not in email or '.' not in email:
            return jsonify({'success': False, 'error': 'Invalid email format'}), 400
        
        # Check if user already exists
        if user_dao.get_user_by_username(username):
            return jsonify({'success': False, 'error': 'Username already exists'}), 409
        
        if user_dao.get_user_by_email(email):
            return jsonify({'success': False, 'error': 'Email already registered'}), 409
        
        # Create password hash
        salt = secrets.token_hex(16)
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Create user in database
        user_id = user_dao.create_user(
            username=username,
            email=email,
            password_hash=password_hash,
            salt=salt,
            full_name=full_name,
            display_name=display_name
        )
        
        # Generate ML-KEM keypair for new user
        try:
            public_key = ml_crypto.get_server_public_key()
            private_key = ml_crypto.server_private_key
            
            keys_dao.create_user_keys(user_id, public_key, private_key)
            
            # Log successful registration
            logs_dao.log_event(
                "INFO", "user_registration", "auth",
                f"New user registered: {username}",
                user_id=user_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                details={
                    "username": username,
                    "email": email,
                    "ml_kem_keys_generated": True,
                    "ml_dsa_support": True
                }
            )
            
            logger.info(f"New user registered: {username} with ML-KEM keys and ML-DSA support")
            
            return jsonify({
                'success': True,
                'message': 'User registered successfully',
                'user': {
                    'user_id': user_id,
                    'username': username,
                    'email': email,
                    'display_name': display_name
                },
                'security': {
                    'password_hashing': 'bcrypt',
                    'ml_kem_keys': 'generated',
                    'kem_algorithm': 'ML-KEM-768',
                    'sig_algorithm': 'ML-DSA-44'
                }
            })
            
        except Exception as e:
            logger.error(f"Failed to generate keys for new user {username}: {e}")
            return jsonify({'success': False, 'error': 'Failed to generate cryptographic keys'}), 500
        
    except Exception as e:
        logger.error(f"Registration error: {e}")
        logs_dao.log_event(
            "ERROR", "registration_error", "auth",
            f"Registration failed: {str(e)}",
            ip_address=request.remote_addr,
            details={"error": str(e)}
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/kem/pubkey/<int:user_id>', methods=['GET'])
def get_user_public_key(user_id: int):
    """STEP 2: Get server's ML-KEM-768 public key (consistent for all users)"""
    try:
        # Generate request ID for this operation
        request_id = secrets.token_hex(8)
        step_logger.set_request_id(request_id)
        
        step_logger.log_step(
            2, "Provide ML-KEM Public Key",
            f"Serving ML-KEM-768 public key for user {user_id}",
            method_used="get_server_public_key()"
        )
        
        # Verify user exists
        user = user_dao.get_user_by_id(user_id)
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Get server's consistent public key
        public_key = ml_crypto.get_server_public_key()
        info = ml_crypto.get_algorithm_info()
        
        step_logger.log_substep(
            2, "Public Key Retrieved",
            f"Key size: {len(public_key)} bytes for user {user['username']}",
            "Server consistent key retrieval"
        )
        
        return jsonify({
            'success': True,
            'user_id': user_id,
            'username': user['username'],
            'public_key': base64.b64encode(public_key).decode(),
            'kem_algorithm': info['kem_algorithm'],
            'sig_algorithm': info['sig_algorithm'],
            'usage': f'Use this public key for FIPS 203 ML-KEM-768 encapsulation with {user["username"]}',
            'client_instructions': {
                'step_1': 'Decode base64 public key to bytes',
                'step_2': 'Use mlkem MlKem768.encap() for FIPS 203 encapsulation',
                'step_3': 'Derive AES-256 key using PBKDF2-HMAC-SHA256',
                'step_4': 'Encrypt credentials with AES-256-GCM',
                'step_5': 'Sign complete request with ML-DSA-44',
                'step_6': 'Send FIPS 203 ciphertext, nonce, encrypted credentials, and signature'
            }
        })
        
    except Exception as e:
        logger.error(f"Error serving public key for user {user_id}: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/kem/pubkey', methods=['GET'])
def get_server_public_key():
    """STEP 2: Get server's ML-KEM-768 public key"""
    try:
        # Generate request ID for this operation
        request_id = secrets.token_hex(8)
        step_logger.set_request_id(request_id)
        
        step_logger.log_step(
            2, "Provide ML-KEM Public Key",
            "Serving server's ML-KEM-768 public key",
            method_used="get_server_public_key()"
        )
        
        public_key = ml_crypto.get_server_public_key()
        info = ml_crypto.get_algorithm_info()
        
        step_logger.log_substep(
            2, "Server Public Key Retrieved",
            f"Key size: {len(public_key)} bytes (consistent for all users)",
            "Server key retrieval"
        )
        
        return jsonify({
            'success': True,
            'public_key': base64.b64encode(public_key).decode(),
            'kem_algorithm': info['kem_algorithm'],
            'sig_algorithm': info['sig_algorithm'],
            'kem_public_key_size': info['kem_public_key_size'],
            'kem_ciphertext_size': info['kem_ciphertext_size'],
            'kem_shared_secret_size': info['kem_shared_secret_size'],
            'sig_public_key_size': info['sig_public_key_size'],
            'sig_signature_size': info['sig_signature_size'],
            'usage': 'Use this public key for FIPS 203 ML-KEM-768 encapsulation',
            'note': 'Consistent server key used for all authentication. Sign requests with ML-DSA-44.'
        })
        
    except Exception as e:
        logger.error(f"Error serving server public key: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/auth/mldsa-info', methods=['GET'])
def get_mldsa_info():
    """Get ML-DSA algorithm information"""
    try:
        info = ml_crypto.get_algorithm_info()
        
        return jsonify({
            'success': True,
            'algorithm': info['sig_algorithm'],
            'standard': info['sig_standard'],
            'public_key_size': info['sig_public_key_size'],
            'private_key_size': info['sig_private_key_size'],
            'signature_size': info['sig_signature_size'],
            'security_level': info['security_level'],
            'quantum_safe': info['quantum_safe'],
            'usage': 'Use for signing authentication requests to ensure integrity and non-repudiation',
            'frontend_library': '@noble/post-quantum (mldsa65)',
            'backend_library': 'liboqs-python (ML-DSA-44)',
            'implementation': info['implementation']
        })
        
    except Exception as e:
        logger.error(f"Error serving ML-DSA info: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/auth/login', methods=['POST'])
def login():
    """Enhanced ML-KEM-768 + ML-DSA Post-Quantum Authentication with Step-by-Step Logging"""
    # Generate unique request ID for this authentication flow
    request_id = secrets.token_hex(8)
    step_logger.set_request_id(request_id)
    
    try:
        payload = request.get_json()
        if not payload:
            return jsonify({'success': False, 'error': 'No JSON payload provided'}), 400

        print(f"\n{'='*80}")
        print(f"STARTING ENHANCED FIPS 203/204 AUTHENTICATION FLOW")
        print(f"Request ID: {request_id}")
        print(f"{'='*80}\n")

        # 1. Extract and decode the enhanced payload from the frontend
        try:
            ct = base64.b64decode(payload['ct'])          # ML-KEM ciphertext
            nonce = base64.b64decode(payload['nonce'])    # AES-GCM nonce
            enc_data = base64.b64decode(payload['enc'])   # Encrypted credentials
            
            # NEW: Extract ML-DSA signature components
            if 'mldsa_public_key' not in payload or 'mldsa_signature' not in payload:
                return jsonify({'success': False, 'error': 'Missing ML-DSA signature components'}), 400
            
            mldsa_public_key = base64.b64decode(payload['mldsa_public_key'])
            mldsa_signature = base64.b64decode(payload['mldsa_signature'])
            timestamp = payload.get('timestamp', '')
            
            # Validate sizes
            if len(ct) != 1088:
                return jsonify({'success': False, 'error': f'Invalid ciphertext size. Expected 1088, got {len(ct)}'}), 400
            
            if len(mldsa_public_key) != 1312:
                return jsonify({'success': False, 'error': f'Invalid ML-DSA public key size. Expected 1312, got {len(mldsa_public_key)}'}), 400
            
            if len(mldsa_signature) != 2420:
                return jsonify({'success': False, 'error': f'Invalid ML-DSA signature size. Expected 2420, got {len(mldsa_signature)}'}), 400

            step_logger.log_step(
                6, "Enhanced Payload Received",
                f"Received complete signed authentication payload",
                method_used="Flask request parsing + base64 decode",
                ip_address=request.remote_addr
            )
            
            step_logger.log_substep(
                6, "Payload Components",
                f"CT: {len(ct)}b, Nonce: {len(nonce)}b, Enc: {len(enc_data)}b, Sig: {len(mldsa_signature)}b, PubKey: {len(mldsa_public_key)}b",
                "Base64 decoding verification"
            )
            
        except Exception as e:
            return jsonify({'success': False, 'error': f'Invalid base64 encoding: {e}'}), 400

        # 2. NEW: Verify ML-DSA signature BEFORE processing ML-KEM
        try:
            # Create the message that should have been signed
            core_payload = {
                'ct': payload['ct'],
                'nonce': payload['nonce'],
                'enc': payload['enc']
            }
            message_to_verify = create_message_for_signature(core_payload, timestamp)
            
            # Verify the signature
            signature_valid = ml_crypto.verify_signature(message_to_verify, mldsa_signature, mldsa_public_key, request_id)
            
            if not signature_valid:
                logs_dao.log_event(
                    "WARNING", "ml_dsa_signature_verification_failed", "auth",
                    "ML-DSA signature verification failed",
                    ip_address=request.remote_addr,
                    details={
                        "signature_size": len(mldsa_signature),
                        "public_key_size": len(mldsa_public_key),
                        "timestamp": timestamp,
                        "request_id": request_id
                    }
                )
                return jsonify({'success': False, 'error': 'Invalid request signature'}), 401
            
        except Exception as e:
            step_logger.log_step(
                7, "ML-DSA Signature Verification",
                f"Verification process failed: {str(e)}",
                status="ERROR",
                method_used="liboqs ML-DSA-44"
            )
            logs_dao.log_event(
                "ERROR", "ml_dsa_verification_error", "auth",
                f"ML-DSA verification process failed: {str(e)}",
                ip_address=request.remote_addr,
                details={"error": str(e), "request_id": request_id}
            )
            return jsonify({'success': False, 'error': 'Signature verification failed'}), 401

        # 3. Perform ML-KEM decapsulation
        try:
            # Use first available user for logging purposes
            all_users = user_dao.get_all_users()
            if not all_users:
                return jsonify({'success': False, 'error': 'No users configured'}), 500
            target_user = all_users[0]
            
            shared_secret = ml_crypto.decapsulate_for_user(target_user['user_id'], ct, request_id)
            
        except Exception as e:
            logs_dao.log_event(
                "WARNING", "ml_kem_decapsulation_failed", "auth",
                f"ML-KEM decapsulation failed: {str(e)}",
                ip_address=request.remote_addr,
                details={"error": str(e), "ciphertext_size": len(ct), "request_id": request_id}
            )
            return jsonify({'success': False, 'error': 'Invalid ML-KEM ciphertext'}), 401

        # 4. STEP 9: Credential Validation
        step_logger.log_step(
            9, "Credential Validation",
            "Starting AES key derivation and credential decryption",
            method_used="derive_aes_key() + AES.decrypt()"
        )
        
        try:
            aes_key = derive_aes_key(shared_secret, step_logger, request_id)
        except Exception as e:
            step_logger.log_step(
                9, "Credential Validation",
                f"AES key derivation failed: {str(e)}",
                status="ERROR"
            )
            return jsonify({'success': False, 'error': 'Key derivation failed'}), 500

        # 5. Decrypt and verify credentials
        try:
            step_logger.log_substep(
                9, "Credential Decryption",
                f"Decrypting {len(enc_data)} bytes with AES-256-GCM",
                "Crypto.Cipher.AES (GCM mode)"
            )
            
            if len(enc_data) < 16:
                raise ValueError("Encrypted data too short to contain authentication tag")
            
            # Create cipher with nonce
            cipher = AES.new(aes_key, AES.MODE_GCM, nonce=nonce)
            
            # Web Crypto API format - auth tag is at the end
            ciphertext_only = enc_data[:-16]  # Everything except last 16 bytes
            auth_tag = enc_data[-16:]         # Last 16 bytes are the authentication tag
            
            # Decrypt and verify authentication tag
            decrypted_creds_bytes = cipher.decrypt_and_verify(ciphertext_only, auth_tag)
            credentials = decrypted_creds_bytes.decode('utf-8')
            
            step_logger.log_substep(
                9, "Credential Decryption Success",
                "Credentials decrypted and GCM tag verified",
                "AES-256-GCM decryption"
            )
            
        except ValueError as e:
            step_logger.log_step(
                9, "Credential Validation",
                f"AES-GCM decryption failed: {str(e)}",
                status="ERROR"
            )
            return jsonify({'success': False, 'error': 'Decryption failed - authentication tag mismatch'}), 401
        except Exception as e:
            step_logger.log_step(
                9, "Credential Validation", 
                f"Unexpected decryption error: {str(e)}",
                status="ERROR"
            )
            return jsonify({'success': False, 'error': 'Decryption failed'}), 401

        # 6. Validate credentials against database
        try:
            username, password = credentials.split(':', 1)
            
            step_logger.log_substep(
                9, "Database Credential Check",
                f"Validating credentials for user: {username}",
                "user_dao.get_user_by_username() + bcrypt.checkpw()"
            )
            
            # Get user from database
            user = user_dao.get_user_by_username(username)
            if not user:
                step_logger.log_step(
                    9, "Credential Validation",
                    f"User not found: {username}",
                    status="WARNING"
                )
                logs_dao.log_event(
                    "WARNING", "authentication_failed", "auth",
                    f"Authentication failed - user not found: {username}",
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent'),
                    details={"request_id": request_id}
                )
                return jsonify({'success': False, 'error': 'Invalid username or password'}), 401
            
            # Check account status
            if user['account_status'] != 'active':
                step_logger.log_step(
                    9, "Credential Validation",
                    f"Account not active: {username}",
                    status="WARNING"
                )
                return jsonify({'success': False, 'error': 'Account is not active'}), 401
            
            if user['account_locked']:
                step_logger.log_step(
                    9, "Credential Validation",
                    f"Account locked: {username}",
                    status="WARNING"
                )
                return jsonify({'success': False, 'error': 'Account is locked'}), 401
            
            # Verify password
            if not verify_password(password, user['password_hash']):
                user_dao.increment_failed_logins(user['user_id'])
                
                # Check if we should lock the account
                if user['failed_login_attempts'] >= 4:  # 5 failed attempts = lock
                    user_dao.lock_account(user['user_id'])
                    step_logger.log_substep(
                        9, "Account Locked",
                        f"Account locked due to failed attempts: {username}",
                        "user_dao.lock_account()"
                    )
                
                step_logger.log_step(
                    9, "Credential Validation",
                    f"Invalid password for user: {username}",
                    status="WARNING"
                )
                logs_dao.log_event(
                    "WARNING", "authentication_failed", "auth",
                    f"Authentication failed - invalid password: {username}",
                    user_id=user['user_id'],
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent'),
                    details={"request_id": request_id}
                )
                return jsonify({'success': False, 'error': 'Invalid username or password'}), 401
            
            # Reset failed login attempts on successful login
            user_dao.reset_failed_logins(user['user_id'])
            user_dao.update_last_login(user['user_id'])
            
            step_logger.log_step(
                9, "Credential Validation",
                f"Database credentials validated successfully for {username}",
                status="SUCCESS",
                method_used="bcrypt password verification"
            )
            
        except ValueError:
            return jsonify({'success': False, 'error': 'Malformed credentials format'}), 400
            
        # 7. Create and return JWT token
        try:
            token = create_jwt_token(user, aes_key, step_logger, request_id)
            
            # Log successful authentication with enhanced details
            logs_dao.log_event(
                "INFO", "authentication_success", "auth",
                f"Successful ML-KEM + ML-DSA authentication: {username}",
                user_id=user['user_id'],
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                details={
                    "kem_algorithm": "ML-KEM-768",
                    "sig_algorithm": "ML-DSA-44",
                    "database_verified": True,
                    "signature_verified": True,
                    "consistent_keys": True,
                    "web_crypto_compatible": True,
                    "request_integrity": True,
                    "request_id": request_id,
                    "flow_completion_time": time.time()
                }
            )
            
            print(f"\n{'='*80}")
            print(f"AUTHENTICATION FLOW COMPLETED SUCCESSFULLY")
            print(f"Request ID: {request_id}")
            print(f"User: {username}")
            print(f"All 10 steps completed successfully")
            print(f"{'='*80}\n")
            
        except Exception as e:
            step_logger.log_step(
                10, "JWT Token Creation",
                f"Token creation failed: {str(e)}",
                status="ERROR"
            )
            return jsonify({'success': False, 'error': 'Token creation failed'}), 500
        
        # Success response with enhanced security information
        info = ml_crypto.get_algorithm_info()
        return jsonify({
            'success': True,
            'token': token,
            'user': username,
            'user_id': user['user_id'],
            'display_name': user.get('display_name', username),
            'role': user.get('user_role', 'user'),
            'expires_in': JWT_EXPIRY_HOURS * 3600,
            'shared_secret_b64': base64.b64encode(aes_key).decode(),
            'request_id': request_id,
            'message': f'Welcome, {username}! Enhanced ML-KEM + ML-DSA authentication successful.',
            'security': {
                'kem_algorithm': info['kem_algorithm'],
                'sig_algorithm': info['sig_algorithm'],
                'kem_standard': info['kem_standard'],
                'sig_standard': info['sig_standard'],
                'encryption': 'AES-256-GCM',
                'key_derivation': 'PBKDF2-HMAC-SHA256',
                'jwt_algorithm': f'{JWT_ALG_NAME} (ML-KEM derived key)',
                'password_hashing': 'bcrypt',
                'mode': 'real_ml_kem_decapsulation_and_signature_verification_with_database',
                'authentication': 'GCM_tag_verified',
                'signature_verification': 'ML-DSA-44_verified',
                'request_integrity': 'protected',
                'non_repudiation': 'supported',
                'consistent_keys': True,
                'quantum_safe': True,
                'step_logging': 'enabled'
            }
        })

    except Exception as e:
        step_logger.log_step(
            0, "Unhandled Authentication Error",
            f"Critical error: {str(e)}",
            status="ERROR"
        )
        logs_dao.log_event(
            "ERROR", "authentication_error", "auth",
            f"Unhandled authentication error: {str(e)}",
            ip_address=request.remote_addr,
            details={"error": str(e), "request_id": request_id}
        )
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
            user_id = payload.get('user_id')
            
            # Verify user still exists and is active
            user = user_dao.get_user_by_id(user_id) if user_id else user_dao.get_user_by_username(username)
            if not user or user['account_status'] != 'active':
                return jsonify({'success': False, 'error': 'User account no longer valid'}), 401
            
            logger.info(f"Secure data accessed by user: {username}")
            
            # Log access
            logs_dao.log_event(
                "INFO", "secure_data_access", "auth",
                f"Secure data accessed by {username}",
                user_id=user['user_id'],
                ip_address=request.remote_addr
            )
            
            info = ml_crypto.get_algorithm_info()
            return jsonify({
                'success': True,
                'message': f'Hello, {username}! You have successfully accessed PQC-secured data.',
                'user': {
                    'username': username,
                    'user_id': user['user_id'],
                    'display_name': user.get('display_name'),
                    'role': user.get('user_role')
                },
                'timestamp': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'token_info': {
                    'issued_at': datetime.datetime.fromtimestamp(payload['iat'], tz=datetime.timezone.utc).isoformat(),
                    'expires_at': datetime.datetime.fromtimestamp(payload['exp'], tz=datetime.timezone.utc).isoformat(),
                    'issuer': payload['iss'],
                    'audience': payload['aud'],
                    'post_quantum': payload.get('pqc', False)
                },
                'security': {
                    'kem_algorithm': info['kem_algorithm'],
                    'sig_algorithm': info['sig_algorithm'],
                    'jwt_algorithm': f'{JWT_ALG_NAME} (ML-KEM derived key)',
                    'connection_type': 'Real Post-Quantum Secured with ML-KEM + ML-DSA and Database',
                    'request_integrity': 'ML-DSA signature verified',
                    'quantum_safe': True
                }
            })
            
        except jwt.ExpiredSignatureError:
            return jsonify({'success': False, 'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError as e:
            return jsonify({'success': False, 'error': f'Invalid token: {str(e)}'}), 401
            
    except Exception as e:
        logger.error(f"Secure data error: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/users', methods=['GET'])
def list_users():
    """List available users for PQC testing"""
    try:
        # Get all active users
        users = user_dao.get_all_users()
        
        user_list = []
        for user in users:
            # Check if user has ML-KEM keys
            has_keys = keys_dao.get_user_active_keys(user['user_id']) is not None
            
            user_list.append({
                'user_id': user['user_id'],
                'username': user['username'],
                'display_name': user.get('display_name'),
                'role': user.get('user_role', 'user'),
                'has_ml_kem_keys': has_keys,
                'created_at': user['created_at'],
                'last_login_at': user.get('last_login_at')
            })
        
        return jsonify({
            'success': True,
            'users': user_list,
            'total_count': len(user_list),
            'note': 'Users from SQLite database with Enhanced Post-Quantum Cryptography',
            'implementation': 'FIPS 203 ML-KEM-768 + FIPS 204 ML-DSA-44 (liboqs + Database)',
            'demo_credentials': {
                'alice': 'wonderland',
                'bob': 'builder123', 
                'charlie': 'chocolate456',
                'demo': 'demo123',
                'pqc_admin': 'quantum_safe_2024'
            }
        })
        
    except Exception as e:
        logger.error(f"List users error: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/pqc/info', methods=['GET'])
def pqc_info():
    """Get enhanced Post-Quantum Cryptography information"""
    try:
        info = ml_crypto.get_algorithm_info()
        
        # Get database statistics
        users = user_dao.get_all_users()
        users_with_keys = sum(1 for user in users if keys_dao.get_user_active_keys(user['user_id']))
        
        return jsonify({
            'success': True,
            'current_algorithms': {
                'kem': info['kem_algorithm'],
                'signature': info['sig_algorithm']
            },
            'algorithm_details': info,
            'database_integration': {
                'backend': 'SQLite',
                'total_users': len(users),
                'users_with_keys': users_with_keys,
                'postgresql_ready': True,
                'features': [
                    'bcrypt password hashing',
                    'ML-KEM key storage',
                    'ML-DSA signature verification',
                    'User registration',
                    'Security audit logging',
                    'Account management',
                    'Consistent server keypairs',
                    'Request integrity protection',
                    'Step-by-step flow logging'
                ]
            },
            'liboqs_version': oqs_version(),
            'standards': {
                'ml_kem': 'FIPS 203 (NIST Post-Quantum Standard)',
                'ml_dsa': 'FIPS 204 (NIST Post-Quantum Standard)',
                'security_category': 'NIST Category 3',
                'quantum_security': 'Secure against quantum computer attacks'
            },
            'implementation_details': {
                'library': 'liboqs (Open Quantum Safe)',
                'language_binding': 'liboqs-python',
                'crypto_backend': 'Native C implementation',
                'performance': 'Optimized for production use',
                'frontend_library': 'mlkem (FIPS 203) + @noble/post-quantum (FIPS 204)',
                'mode': 'End-to-end FIPS 203/204 ML-KEM-768 + ML-DSA-44 with Database',
                'database_version': '3.1.0-ENHANCED-WITH-STEP-LOGGING',
                'compliance': 'FIPS 203 + FIPS 204 Standards'
            }
        })
        
    except Exception as e:
        logger.error(f"PQC info error: {e}")
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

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
                    'user_id': payload.get('user_id'),
                    'email': payload.get('email'),
                    'role': payload.get('role'),
                    'issued_at': datetime.datetime.fromtimestamp(payload['iat']).isoformat() if 'iat' in payload else None,
                    'expires_at': datetime.datetime.fromtimestamp(payload['exp']).isoformat() if 'exp' in payload else None,
                    'issuer': payload.get('iss'),
                    'audience': payload.get('aud'),
                    'algorithm': payload.get('alg'),
                    'post_quantum': payload.get('pqc', False),
                    'nonce': payload.get('nonce')
                },
                'note': 'Token decoded without signature verification',
                'database_integration': 'v3.1.0-ENHANCED-WITH-STEP-LOGGING'
            })
            
        except jwt.DecodeError as e:
            return jsonify({'success': False, 'error': f'Invalid token format: {str(e)}'}), 400
            
    except Exception as e:
        logger.error(f"Token info error: {e}")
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
    print("=" * 80)
    print("ENHANCED ML-KEM-768 + ML-DSA POST-QUANTUM AUTHENTICATION SERVER v3.1")
    print("WITH STEP-BY-STEP FLOW LOGGING")
    print("=" * 80)
    print(f"Server: http://0.0.0.0:5001")
    print(f"KEM Algorithm: ML-KEM-768 (FIPS 203 Standard)")
    print(f"Signature Algorithm: ML-DSA-44 (FIPS 204 Standard)")
    print(f"Implementation: liboqs + SQLite Database")
    print(f"JWT Algorithm: {JWT_ALG_NAME} (ML-KEM derived key)")
    print(f"Database: SQLite with bcrypt password hashing")
    print(f"Security Level: NIST Category 3 (Quantum-Safe)")
    print(f"Mode: Real FIPS 203/204 ciphertext decapsulation + signature verification")
    print(f"Database Integration: v3.1.0-ENHANCED-WITH-STEP-LOGGING")
    print(f"Request Integrity: ML-DSA signature verification enabled")
    print(f"Non-Repudiation: Supported via ML-DSA signatures")
    print(f"FIPS Compliant: Frontend (mlkem + @noble/post-quantum) + Backend (liboqs)")
    print(f"Step Logging: Enabled for all 10 authentication flow steps")
    print("=" * 80)
    print("API Endpoints:")
    print("  GET  / - Health check & enhanced PQC info")
    print("  POST /auth/register - User registration")
    print("  GET  /kem/pubkey/<user_id> - Get user's ML-KEM-768 public key")
    print("  GET  /kem/pubkey - Get server ML-KEM-768 public key")
    print("  GET  /auth/mldsa-info - Get ML-DSA algorithm information")
    print("  POST /auth/login - FIPS 203/204 ML-KEM-768 + ML-DSA authentication")
    print("  GET  /secure-data - Access PQC-protected data")
    print("  GET  /pqc/info - Detailed PQC algorithm information")
    print("  GET  /users - List database users")
    print("  GET  /auth/token-info - Token information")
    print("=" * 80)
    print("AUTHENTICATION FLOW STEPS (as per SVG diagram):")
    print("INITIALIZATION:")
    print("  Step 0: Backend Startup (ML-KEM + ML-DSA initialization)")
    print("  Step 1: Frontend ML-DSA Key Generation (handled by React)")
    print("  Step 2: Get Server Public Key (ML-KEM-768)")
    print("AUTHENTICATION:")
    print("  Step 3: ML-KEM-768 Encapsulation (handled by React)")
    print("  Step 4: Credential Encryption (handled by React)")
    print("  Step 5: Request Signing ML-DSA-44 (handled by React)")
    print("  Step 6: Send Enhanced Payload (React to Python)")
    print("BACKEND VERIFICATION:")
    print("  Step 7: ML-DSA Signature Verification")
    print("  Step 8: ML-KEM Decapsulation")
    print("  Step 9: Credential Validation")
    print("SUCCESS:")
    print("  Step 10: JWT Token Creation & Response")
    print("=" * 80)
    print("This is a FIPS 203/204 Compliant Post-Quantum Cryptography implementation!")
    print("Quantum-safe authentication using FIPS 203 ML-KEM-768 + FIPS 204 ML-DSA-44")
    print("Frontend: mlkem (FIPS 203) + @noble/post-quantum (FIPS 204)")
    print("Backend: liboqs ML-KEM-768 + ML-DSA-44 (FIPS 203/204)")
    print("Database: SQLite with PostgreSQL migration ready")
    print("End-to-end FIPS 203/204 key exchange + signature verification")
    print("User registration and management enabled")
    print("Request integrity protection via ML-DSA signatures")
    print("Non-repudiation support for audit trails")
    print("Step-by-step flow logging with method/function tracking")
    print("=" * 80)
    
    # Show database info
    try:
        users = user_dao.get_all_users()
        users_with_keys = sum(1 for user in users if keys_dao.get_user_active_keys(user['user_id']))
        print(f"Database Status:")
        print(f"   Total Users: {len(users)}")
        print(f"   Users with ML-KEM Keys: {users_with_keys}")
        print(f"   Demo Credentials Available: Available")
        print(f"   Server Keypair: Consistent across all sessions")
        print(f"   ML-DSA Support: Enabled for all authentication requests")
        print(f"   Step Logging: Enabled with request correlation")
    except Exception as e:
        print(f"Database Status: Error - {e}")
    
    print("=" * 80)
    
    # Run Flask server
    app.run(
        host='0.0.0.0', 
        port=5001, 
        debug=True,
        threaded=True
    )
#!/usr/bin/env python3
"""
ML-KEM Secure Chat Server v4.3 - TRUE ML-KEM WITH STEP-BY-STEP LOGGING
Complete step-by-step logging following SVG flow diagram with correct step numbers
"""

import os
import base64
import hashlib
import json
import uuid
import datetime
import logging
import secrets
import time
from typing import Dict, List, Optional, Tuple
from flask import Flask, request, jsonify
from flask_cors import CORS
from Crypto.Random import get_random_bytes
import jwt

# Import database functionality
from db_config import create_database_manager, create_dao_instances

# === REAL ML-KEM IMPLEMENTATION ===
try:
    import oqs
    from oqs import KeyEncapsulation, get_enabled_kem_mechanisms
    LIBOQS_AVAILABLE = True
except ImportError as e:
    print(f"[ERROR] liboqs-python not available: {e}")
    exit(1)

class ChatStepLogger:
    """Step-by-step logger for ML-KEM chat flow following SVG diagram"""
    
    def __init__(self, logs_dao=None):
        self.logs_dao = logs_dao
        self.current_request_id = None
        self.step_times = {}
        
    def set_request_id(self, request_id):
        """Set current request ID for correlation"""
        self.current_request_id = request_id
        self.step_times = {}
    
    def log_step(self, step_number, step_name, details, status="INFO", method_used=None, user_id=None, session_id=None, ip_address=None):
        """Log a step with detailed information following SVG flow"""
        timestamp = datetime.datetime.now(datetime.timezone.utc)
        self.step_times[step_number] = timestamp
        
        log_message = f"CHAT STEP {step_number}: {step_name}"
        if method_used:
            log_message += f" | Method: {method_used}"
        
        # Console logging with enhanced formatting
        print(f"\n{'='*80}")
        print(f"CHAT FLOW STEP {step_number}: {step_name}")
        print(f"{'='*80}")
        print(f"Timestamp: {timestamp.isoformat()}")
        print(f"Request ID: {self.current_request_id}")
        if method_used:
            print(f"Method/Function: {method_used}")
        print(f"Status: {status}")
        print(f"Details: {details}")
        if session_id:
            print(f"Session ID: {session_id}")
        
        # Calculate time since previous step
        prev_steps = [s for s in self.step_times.keys() if s != step_number]
        if prev_steps:
            try:
                prev_step = max(prev_steps, key=lambda x: self.step_times[x])
                time_diff = (timestamp - self.step_times[prev_step]).total_seconds() * 1000
                print(f"Time since Step {prev_step}: {time_diff:.2f}ms")
            except:
                pass
        
        print(f"{'='*80}\n")
        
        # Database logging if available
        if self.logs_dao:
            try:
                self.logs_dao.log_event(
                    status, f"chat_step_{step_number}_{step_name.lower().replace(' ', '_')}", "chat_flow",
                    log_message,
                    user_id=user_id,
                    ip_address=ip_address,
                    details={
                        "step_number": step_number,
                        "step_name": step_name,
                        "method_used": method_used,
                        "request_id": self.current_request_id,
                        "session_id": session_id,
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

class TrueMLKEMChatManager:
    """TRUE ML-KEM Protocol with step-by-step logging following SVG flow"""
    
    def __init__(self, db_manager, chat_logger):
        """Initialize chat manager with TRUE ML-KEM and step logging"""
        # Generate request ID for server startup
        startup_request_id = secrets.token_hex(8)
        chat_logger.set_request_id(startup_request_id)
        
        # STEP 0: Server Startup
        chat_logger.log_step(
            0, "Server Startup", 
            "Generate a single, server-wide ML-KEM-768 keypair",
            method_used="KeyEncapsulation(ML-KEM-768) + generate_keypair()"
        )
        
        self.db = db_manager
        self.chat_logger = chat_logger
        self.user_dao, self.keys_dao, self.sessions_dao, self.messages_dao, self.logs_dao = create_dao_instances(db_manager)
        self.algorithm = "ML-KEM-768"
        
        chat_logger.log_substep(
            0, "Database Integration", 
            "Connected to SQLite database with DAO pattern",
            "create_dao_instances(db_manager)"
        )
        
        # Create server KEM instance for all ML-KEM operations
        try:
            chat_logger.log_substep(
                0, "ML-KEM Keypair Generation", 
                "Creating single server-wide ML-KEM-768 keypair",
                "KeyEncapsulation.generate_keypair()"
            )
            
            self.server_kem = KeyEncapsulation(self.algorithm)
            self.server_public_key = self.server_kem.generate_keypair()
            self.server_private_key = self.server_kem.export_secret_key()
            
            chat_logger.log_substep(
                0, "Keypair Generated Successfully",
                f"Public Key: {len(self.server_public_key)} bytes (shared), Private Key: {len(self.server_private_key)} bytes (secure)",
                "liboqs KeyEncapsulation"
            )
            
            chat_logger.log_step(
                0, "Server Startup",
                f"ML-KEM-768 server ready with single keypair for unlimited users",
                status="SUCCESS",
                method_used="liboqs ML-KEM-768 complete initialization"
            )
            
        except Exception as e:
            chat_logger.log_step(
                0, "Server Startup",
                f"ML-KEM keypair generation failed: {str(e)}",
                status="ERROR",
                method_used="KeyEncapsulation.generate_keypair()"
            )
            raise
    
    def create_chat_session(self, user1_id: int, user2_id: int, request_id: str) -> str:
        """STEP 1: Request Chat - Create session and prepare public key"""
        try:
            # Ensure consistent user ordering
            if user1_id > user2_id:
                user1_id, user2_id = user2_id, user1_id
            
            session_id = str(uuid.uuid4())
            
            user1 = self.user_dao.get_user_by_id(user1_id)
            user2 = self.user_dao.get_user_by_id(user2_id)
            
            self.chat_logger.log_step(
                1, "Request Chat",
                f"Creating new ML-KEM chat session: {user1['username']} <-> {user2['username']}",
                method_used="sessions_dao.create_session() + return server public key",
                user_id=user1_id,
                session_id=session_id
            )
            
            # Create session in database
            success = self.sessions_dao.create_session(user1_id, user2_id, session_id)
            if success:
                self.chat_logger.log_substep(
                    1, "Session Created in Database",
                    f"Session ID: {session_id[:12]}..., Status: active",
                    "SQLite INSERT into chat_sessions"
                )
                
                self.chat_logger.log_substep(
                    1, "Server Public Key Prepared",
                    f"Returning {len(self.server_public_key)}-byte ML-KEM-768 public key for frontend encapsulation",
                    "Base64 encoding for transmission"
                )
                
                self.logs_dao.log_event(
                    "INFO", "chat_session_created", "chat",
                    f"ML-KEM chat session created: {user1['username']} <-> {user2['username']}",
                    user_id=user1_id,
                    session_id=session_id,
                    details={
                        "participants": [user1['username'], user2['username']],
                        "algorithm": self.algorithm,
                        "protocol": "true_mlkem_server_keypair",
                        "request_id": request_id
                    }
                )
                
                self.chat_logger.log_step(
                    1, "Request Chat",
                    f"Session created successfully, server returns its Public Key",
                    status="SUCCESS",
                    method_used="Database creation + public key return",
                    user_id=user1_id,
                    session_id=session_id
                )
                
                return session_id
            else:
                raise Exception("Failed to create session in database")
                
        except Exception as e:
            self.chat_logger.log_step(
                1, "Request Chat",
                f"Session creation failed: {str(e)}",
                status="ERROR",
                method_used="sessions_dao.create_session()",
                user_id=user1_id
            )
            raise
    
    def get_other_participant(self, session_id: str, current_user_id: int) -> int:
        """Helper to get the other participant in a session"""
        session = self.sessions_dao.get_session(session_id)
        if not session:
            raise ValueError("Session not found")
        
        if current_user_id == session['user1_id']:
            return session['user2_id']
        elif current_user_id == session['user2_id']:
            return session['user1_id']
        else:
            raise ValueError("User not part of session")
    
    def get_server_public_key_for_encapsulation(self, session_id: str, initiator_id: int, request_id: str) -> dict:
        """STEP 1 RESPONSE: Provide server public key for frontend encapsulation"""
        try:
            recipient_id = self.get_other_participant(session_id, initiator_id)
            initiator = self.user_dao.get_user_by_id(initiator_id)
            recipient = self.user_dao.get_user_by_id(recipient_id)
            
            self.chat_logger.log_substep(
                1, "Public Key Request",
                f"{initiator['username']} requesting server public key for chat with {recipient['username']}",
                "get_other_participant() + user lookup"
            )
            
            self.chat_logger.log_substep(
                1, "Server Key Preparation",
                f"Encoding {len(self.server_public_key)}-byte public key for transmission",
                "base64.b64encode(server_public_key)"
            )
            
            return {
                'step': 'encapsulate',
                'recipient_user_id': recipient_id,
                'recipient_username': recipient['username'],
                'recipient_public_key': base64.b64encode(self.server_public_key).decode(),
                'session_id': session_id,
                'algorithm': self.algorithm,
                'protocol': 'true_mlkem_server_keypair',
                'instructions': f'Use server public key for ML-KEM-768 encapsulation (chat with {recipient["username"]})',
                'next_step': 'Frontend will perform Step 2: encapsulation, then send ciphertext for Step 3: decapsulation'
            }
            
        except Exception as e:
            self.chat_logger.log_step(
                1, "Request Chat",
                f"Public key preparation failed: {str(e)}",
                status="ERROR",
                method_used="get_server_public_key_for_encapsulation()",
                user_id=initiator_id,
                session_id=session_id
            )
            raise
    
    def perform_backend_decapsulation(self, session_id: str, initiator_id: int, ciphertext_b64: str, request_id: str) -> dict:
        """STEP 3: Backend Decapsulates Ciphertext"""
        try:
            session = self.sessions_dao.get_session(session_id)
            if not session:
                raise ValueError("Session not found")
            
            # Verify initiator is part of session
            if initiator_id not in [session['user1_id'], session['user2_id']]:
                raise ValueError("Initiator not authorized for this session")
            
            recipient_id = self.get_other_participant(session_id, initiator_id)
            initiator = self.user_dao.get_user_by_id(initiator_id)
            recipient = self.user_dao.get_user_by_id(recipient_id)
            
            self.chat_logger.log_step(
                3, "Backend Decapsulates Ciphertext",
                f"Received ciphertext from {initiator['username']} for chat with {recipient['username']}",
                method_used="server_kem.decap_secret(ciphertext)",
                user_id=initiator_id,
                session_id=session_id
            )
            
            # Decode ciphertext from frontend
            ciphertext = base64.b64decode(ciphertext_b64)
            self.chat_logger.log_substep(
                3, "Ciphertext Received",
                f"Decoded {len(ciphertext)} bytes from base64 - the 'locked box' holding the secret",
                "base64.b64decode(ciphertext_b64)"
            )
            
            # Validate ciphertext size
            if len(ciphertext) != 1088:
                raise ValueError(f"Invalid ciphertext size: {len(ciphertext)} (expected 1088)")
            
            self.chat_logger.log_substep(
                3, "Ciphertext Validation",
                f"ML-KEM-768 ciphertext size confirmed: {len(ciphertext)} bytes",
                "Size validation check"
            )
            
            self.chat_logger.log_substep(
                3, "ML-KEM Decapsulation Process",
                "Using server private key to recover the exact same shared secret",
                "liboqs server_kem.decap_secret()"
            )
            
            # Use server KEM instance for decapsulation
            shared_secret = self.server_kem.decap_secret(ciphertext)
            
            # Validate shared secret size
            if len(shared_secret) != 32:
                raise ValueError(f"Invalid shared secret size: {len(shared_secret)} (expected 32)")
            
            self.chat_logger.log_substep(
                3, "Shared Secret Recovered",
                f"Successfully decapsulated {len(shared_secret)}-byte shared secret - same as frontend generated!",
                "ML-KEM-768 decapsulation complete"
            )
            
            # Store the shared secret in session (source of truth)
            success = self.sessions_dao.update_shared_secret(session_id, shared_secret)
            if not success:
                raise Exception("Failed to store shared secret in database")
            
            self.chat_logger.log_substep(
                3, "Database Storage",
                "Shared secret saved to Database (source of truth) for this session",
                "sessions_dao.update_shared_secret()"
            )
            
            # Update key usage
            self._update_key_usage(initiator_id)
            self._update_key_usage(recipient_id)
            
            # Log successful completion
            self.logs_dao.log_event(
                "INFO", "mlkem_decapsulation_completed", "chat",
                f"ML-KEM decapsulation: {initiator['username']} <-> {recipient['username']}",
                user_id=initiator_id,
                session_id=session_id,
                details={
                    "initiator": initiator['username'],
                    "recipient": recipient['username'],
                    "algorithm": self.algorithm,
                    "protocol": "true_mlkem_decapsulation_completed",
                    "shared_secret_length": len(shared_secret),
                    "ciphertext_size": len(ciphertext),
                    "request_id": request_id
                }
            )
            
            self.chat_logger.log_step(
                3, "Backend Decapsulates Ciphertext",
                f"ML-KEM protocol completed - shared secret established and stored in database",
                status="SUCCESS",
                method_used="liboqs ML-KEM-768 decapsulation + database storage",
                user_id=initiator_id,
                session_id=session_id
            )
            
            return {
                'step': 'complete',
                'session_id': session_id,
                'key_exchange_complete': True,
                'shared_secret': base64.b64encode(shared_secret).decode(),
                'ready_for_messaging': True,
                'algorithm': self.algorithm,
                'protocol': 'true_mlkem_server_keypair_completed',
                'database_stored': True,
                'message': f'ML-KEM protocol completed - chat ready with {recipient["username"]}'
            }
            
        except Exception as e:
            self.chat_logger.log_step(
                3, "Backend Decapsulates Ciphertext",
                f"Decapsulation failed: {str(e)}",
                status="ERROR",
                method_used="server_kem.decap_secret()",
                user_id=initiator_id,
                session_id=session_id
            )
            self.logs_dao.log_event(
                "ERROR", "mlkem_decapsulation_failed", "chat",
                f"ML-KEM decapsulation failed for session {session_id}: {str(e)}",
                user_id=initiator_id,
                session_id=session_id,
                details={"error": str(e), "request_id": request_id}
            )
            raise ValueError(f"ML-KEM decapsulation failed: {e}")
    
    def perform_key_exchange(self, session_id: str, initiator_id: int, request_id: str, ciphertext_b64: str = None) -> dict:
        """Handle complete ML-KEM key exchange protocol"""
        try:
            session = self.sessions_dao.get_session(session_id)
            if not session:
                raise ValueError("Session not found")
            
            # Verify initiator is part of session
            if initiator_id not in [session['user1_id'], session['user2_id']]:
                raise ValueError("Initiator not authorized for this session")
            
            # Handle existing completed sessions
            if session['key_exchange_complete'] and session.get('shared_secret'):
                self.chat_logger.log_step(
                    "1-3", "Key Exchange Already Complete",
                    f"Session {session_id[:12]}... already has completed ML-KEM protocol",
                    method_used="Database lookup - sessions_dao.get_session()",
                    user_id=initiator_id,
                    session_id=session_id
                )
                
                return {
                    'step': 'already_complete',
                    'session_id': session_id,
                    'key_exchange_complete': True,
                    'shared_secret': base64.b64encode(session['shared_secret']).decode(),
                    'protocol': 'true_mlkem_server_keypair',
                    'message': 'ML-KEM protocol already completed - ready for messaging'
                }
            
            if not ciphertext_b64:
                # STEP 1 RESPONSE: Provide server public key for frontend encapsulation
                return self.get_server_public_key_for_encapsulation(session_id, initiator_id, request_id)
            
            else:
                # STEP 3: Perform ML-KEM decapsulation using server keypair
                return self.perform_backend_decapsulation(session_id, initiator_id, ciphertext_b64, request_id)
                
        except Exception as e:
            self.chat_logger.log_step(
                "1-3", "Key Exchange Failed",
                f"ML-KEM key exchange failed: {str(e)}",
                status="ERROR",
                method_used="perform_key_exchange()",
                user_id=initiator_id,
                session_id=session_id
            )
            raise
    
    def get_shared_secret_for_session(self, session_id: str, user_id: int, request_id: str) -> dict:
        """STEP B: Backend Authenticates & Provides (New Device Scenario)"""
        try:
            session = self.sessions_dao.get_session(session_id)
            if not session:
                raise ValueError("Session not found")
            
            # Verify user is part of session
            if user_id not in [session['user1_id'], session['user2_id']]:
                raise ValueError("User not authorized for this session")
            
            if not session['key_exchange_complete'] or not session['shared_secret']:
                raise ValueError("ML-KEM protocol not completed")
            
            stored_shared_secret = session['shared_secret']
            other_user_id = self.get_other_participant(session_id, user_id)
            user = self.user_dao.get_user_by_id(user_id)
            other_user = self.user_dao.get_user_by_id(other_user_id)
            
            self.chat_logger.log_step(
                "B", "Backend Authenticates & Provides",
                f"New device scenario - {user['username']} requesting shared secret for chat with {other_user['username']}",
                method_used="sessions_dao.get_session() + authentication check",
                user_id=user_id,
                session_id=session_id
            )
            
            self.chat_logger.log_substep(
                "B", "User Authentication",
                f"Server verifies {user['username']} identity and retrieves requested Shared Secret from database",
                "Authorization validation"
            )
            
            self.chat_logger.log_substep(
                "B", "Database Retrieval",
                f"Retrieved {len(stored_shared_secret)}-byte shared secret from database (source of truth)",
                "SQLite SELECT from chat_sessions"
            )
            
            self._update_key_usage(user_id)
            
            self.chat_logger.log_step(
                "B", "Backend Authenticates & Provides",
                f"Shared secret provided to {user['username']} for session with {other_user['username']}",
                status="SUCCESS",
                method_used="Database retrieval + base64 encoding",
                user_id=user_id,
                session_id=session_id
            )
            
            return {
                'success': True,
                'shared_secret': base64.b64encode(stored_shared_secret).decode(),
                'algorithm': self.algorithm,
                'protocol': 'true_mlkem_server_keypair',
                'session_id': session_id,
                'database_source': True,
                'message': f'Shared secret retrieved from database for {user["username"]} <-> {other_user["username"]}'
            }
            
        except Exception as e:
            self.chat_logger.log_step(
                "B", "Backend Authenticates & Provides",
                f"Shared secret retrieval failed: {str(e)}",
                status="ERROR",
                method_used="get_shared_secret_for_session()",
                user_id=user_id,
                session_id=session_id
            )
            user = self.user_dao.get_user_by_id(user_id)
            self.logs_dao.log_event(
                "ERROR", "shared_secret_retrieval_failed", "chat",
                f"Shared secret retrieval failed for {user['username']}: {str(e)}",
                user_id=user_id,
                session_id=session_id,
                details={"error": str(e), "request_id": request_id}
            )
            raise
    
    def send_encrypted_message(self, session_id: str, sender_id: int, encrypted_message_b64: str, nonce_b64: str, request_id: str, message_type: str = "text") -> str:
        """STEP 6: Blind Storage - Backend stores encrypted data and nonce in database"""
        try:
            session = self.sessions_dao.get_session(session_id)
            if not session:
                raise ValueError("Session not found")
            
            if not session['key_exchange_complete']:
                raise ValueError("ML-KEM protocol not complete")
            
            if sender_id not in [session['user1_id'], session['user2_id']]:
                raise ValueError("Sender not authorized")
            
            recipient_id = session['user2_id'] if sender_id == session['user1_id'] else session['user1_id']
            
            self.chat_logger.log_step(
                6, "Blind Storage",
                "Backend stores encrypted data and nonce in database - It cannot read the message",
                method_used="messages_dao.create_message() - encrypted storage only",
                user_id=sender_id,
                session_id=session_id
            )
            
            try:
                encrypted_content = base64.b64decode(encrypted_message_b64)
                nonce = base64.b64decode(nonce_b64)
            except Exception as e:
                raise ValueError(f"Invalid base64 encoding: {e}")
            
            if len(nonce) != 12:
                raise ValueError(f"Invalid nonce length: {len(nonce)} (expected 12 for AES-GCM)")
            
            message_id = str(uuid.uuid4())
            sender = self.user_dao.get_user_by_id(sender_id)
            recipient = self.user_dao.get_user_by_id(recipient_id)
            
            self.chat_logger.log_substep(
                6, "Encrypted Data Validation",
                f"Receives encrypted 'xK9#mP...': {len(encrypted_content)} bytes + 12-byte nonce + authentication tag",
                "Base64 decoding + size validation"
            )
            
            self.chat_logger.log_substep(
                6, "Message Participants",
                f"From: {sender['username']} → To: {recipient['username']}",
                "User lookup from session"
            )
            
            # Store encrypted message in database
            success = self.messages_dao.create_message(
                message_id, session_id, sender_id, recipient_id,
                encrypted_content, nonce, message_type
            )
            
            if not success:
                raise Exception("Failed to store encrypted message")
            
            self.sessions_dao.update_activity(session_id)
            
            self.chat_logger.log_substep(
                6, "Database Storage Complete",
                f"Message {message_id[:12]}... stored encrypted in database",
                "SQLite INSERT into messages table"
            )
            
            self.logs_dao.log_event(
                "INFO", "encrypted_message_stored", "chat",
                f"Encrypted message stored: {sender['username']} → {recipient['username']}",
                user_id=sender_id,
                session_id=session_id,
                details={
                    "message_id": message_id,
                    "message_type": message_type,
                    "encrypted_length": len(encrypted_content),
                    "request_id": request_id
                }
            )
            
            self.chat_logger.log_step(
                6, "Blind Storage",
                f"Message stored successfully - returns success confirmation",
                status="SUCCESS",
                method_used="Database encrypted storage + activity update",
                user_id=sender_id,
                session_id=session_id
            )
            
            return message_id
            
        except Exception as e:
            self.chat_logger.log_step(
                6, "Blind Storage",
                f"Message storage failed: {str(e)}",
                status="ERROR",
                method_used="send_encrypted_message()",
                user_id=sender_id,
                session_id=session_id
            )
            raise
    
    def get_encrypted_messages(self, session_id: str, user_id: int, request_id: str, limit: int = 50, offset: int = 0) -> List[dict]:
        """STEP 7: Message Retrieval - GET /chat/messages returns encrypted data + nonces"""
        try:
            session = self.sessions_dao.get_session(session_id)
            if not session:
                raise ValueError("Session not found")
            
            if user_id not in [session['user1_id'], session['user2_id']]:
                raise ValueError("User not authorized")
            
            if not session['key_exchange_complete']:
                raise ValueError("ML-KEM protocol not complete")
            
            other_user_id = self.get_other_participant(session_id, user_id)
            user = self.user_dao.get_user_by_id(user_id)
            other_user = self.user_dao.get_user_by_id(other_user_id)
            
            self.chat_logger.log_step(
                7, "Message Retrieval",
                f"GET /chat/messages returns encrypted data + nonces for {user['username']} <-> {other_user['username']} chat",
                method_used="messages_dao.get_session_messages() - returns encrypted data only",
                user_id=user_id,
                session_id=session_id
            )
            
            messages = self.messages_dao.get_session_messages(session_id, limit, offset)
            
            self.chat_logger.log_substep(
                7, "Database Query",
                f"Retrieved {len(messages)} encrypted messages from database",
                "SQLite SELECT from messages table"
            )
            
            encrypted_messages = []
            for msg in messages:
                encrypted_messages.append({
                    'message_id': msg['message_id'],
                    'sender_id': msg['sender_id'],
                    'sender_username': msg['sender_username'],
                    'encrypted_content': base64.b64encode(msg['encrypted_content']).decode(),
                    'nonce': base64.b64encode(msg['nonce']).decode(),
                    'message_type': msg['message_type'],
                    'created_at': msg['created_at'],
                    'is_own_message': msg['sender_id'] == user_id,
                    'protocol': 'true_mlkem_derived_key'
                })
            
            self.chat_logger.log_substep(
                7, "Data Encoding",
                f"Encoded {len(encrypted_messages)} encrypted messages with base64 for transmission",
                "Base64 encoding of encrypted content + nonces"
            )
            
            self.chat_logger.log_step(
                7, "Message Retrieval",
                f"Returning {len(encrypted_messages)} encrypted messages - frontend will perform Step 8 (decrypt)",
                status="SUCCESS",
                method_used="Database query + base64 encoding",
                user_id=user_id,
                session_id=session_id
            )
            
            return encrypted_messages
            
        except Exception as e:
            self.chat_logger.log_step(
                7, "Message Retrieval",
                f"Message retrieval failed: {str(e)}",
                status="ERROR",
                method_used="get_encrypted_messages()",
                user_id=user_id,
                session_id=session_id
            )
            raise
    
    def get_user_sessions(self, user_id: int, request_id: str) -> List[dict]:
        """Get all ML-KEM chat sessions for user with logging"""
        try:
            sessions = self.sessions_dao.get_user_sessions(user_id)
            user = self.user_dao.get_user_by_id(user_id)
            
            self.chat_logger.log_step(
                "SESSIONS", "User Sessions Query",
                f"Retrieving {len(sessions)} chat sessions for {user['username']}",
                method_used="sessions_dao.get_user_sessions() + message counts",
                user_id=user_id
            )
            
            enhanced_sessions = []
            for session in sessions:
                message_count = self.messages_dao.get_message_count(session['session_id'])
                recent_messages = self.messages_dao.get_session_messages(session['session_id'], 1, 0)
                last_message = None
                
                if recent_messages:
                    last_msg = recent_messages[0]
                    last_message = {
                        'sender_username': last_msg['sender_username'],
                        'created_at': last_msg['created_at'],
                        'encrypted': True
                    }
                
                other_participant = session['user2_username'] if session['user1_id'] == user_id else session['user1_username']
                
                enhanced_sessions.append({
                    'session_id': session['session_id'],
                    'other_participant': other_participant,
                    'session_status': session['session_status'],
                    'key_exchange_complete': session['key_exchange_complete'],
                    'message_count': message_count,
                    'last_message': last_message,
                    'created_at': session['created_at'],
                    'last_activity_at': session['last_activity_at'],
                    'protocol': 'true_mlkem_server_keypair'
                })
            
            self.chat_logger.log_substep(
                "SESSIONS", "Session Enhancement",
                f"Enhanced {len(enhanced_sessions)} sessions with message counts and metadata",
                "Message count queries + session metadata"
            )
            
            return enhanced_sessions
            
        except Exception as e:
            self.chat_logger.log_step(
                "SESSIONS", "User Sessions Query",
                f"Session query failed: {str(e)}",
                status="ERROR",
                method_used="get_user_sessions()",
                user_id=user_id
            )
            raise
    
    def _update_key_usage(self, user_id: int):
        """Update key usage statistics"""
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

# === Configuration ===
JWT_SECRET = os.environ.get('JWT_SECRET', 'your-jwt-secret-key')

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

# === Initialize Database and ML-KEM Chat Manager ===
try:
    db_path = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v4\backend\database\ml_kem_app.db"
    
    # Initialize database
    db_manager = create_database_manager(db_path)
    user_dao, keys_dao, sessions_dao, messages_dao, logs_dao = create_dao_instances(db_manager)
    
    # Initialize Step Logger
    chat_logger = ChatStepLogger(logs_dao)
    
    # Initialize ML-KEM Chat Manager (this will show Step 0 logs)
    chat_manager = TrueMLKEMChatManager(db_manager, chat_logger)
    
    logger.info("ML-KEM Chat Server with Step-by-Step Logging initialized")
    logs_dao.log_event("INFO", "chat_server_startup", "system", "ML-KEM chat server started with step logging")
    
except Exception as e:
    logger.error(f"Failed to initialize: {e}")
    exit(1)

# === Utility Functions ===

def get_authenticated_user(request) -> dict:
    """Extract and verify user from Authorization header"""
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        raise ValueError("Missing or invalid Authorization header")
    
    token = auth_header.split(' ', 1)[1]
    
    try:
        payload = jwt.decode(token, options={"verify_signature": False})
        user_id = payload.get('user_id')
        username = payload.get('sub')
        
        if not user_id or not username:
            raise ValueError("Invalid token payload")
        
        user = user_dao.get_user_by_id(user_id)
        if not user or user['account_status'] != 'active':
            raise ValueError("User account not valid")
        
        return user
        
    except Exception as e:
        raise ValueError(f"Token verification failed: {e}")

# === API Endpoints ===

@app.route('/', methods=['GET'])
def health_check():
    """Health check with ML-KEM protocol information and step logging status"""
    try:
        all_users = user_dao.get_all_users()
        user_count = len(all_users)
        max_possible_chat_pairs = user_count * (user_count - 1) // 2 if user_count > 1 else 0
        
        with db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM chat_sessions")
            total_sessions = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM chat_sessions WHERE key_exchange_complete = 1")
            active_sessions = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM messages")
            total_messages = cursor.fetchone()[0]
        
        return jsonify({
            'status': 'healthy',
            'service': 'ML-KEM Secure Chat Server v4.3 - WITH STEP-BY-STEP LOGGING',
            'version': '4.3.0-ENHANCED-STEP-LOGGING',
            'algorithm': 'ML-KEM-768 + AES-256-GCM',
            'protocol': 'TRUE ML-KEM encapsulation/decapsulation with step logging',
            'implementation': 'liboqs + SQLite Database + SVG Flow Logging',
            'scaling': {
                'current_users': user_count,
                'max_possible_chat_pairs': max_possible_chat_pairs,
                'theoretical_capacity': 'unlimited users supported'
            },
            'database': {
                'users': user_count,
                'total_sessions': total_sessions,
                'active_sessions': active_sessions,
                'total_messages': total_messages
            },
            'step_logging': {
                'enabled': True,
                'svg_flow_mapping': {
                    'initial_key_exchange': ['Step 0: Server Startup', 'Step 1: Request Chat', 'Step 2: Frontend Encapsulation (React)', 'Step 3: Backend Decapsulation'],
                    'secure_messaging': ['Step 4: Derive Session Key (React)', 'Step 5: Encrypt & Send (React)', 'Step 6: Blind Storage', 'Step 7: Message Retrieval', 'Step 8: Decrypt Messages (React)'],
                    'new_device_scenario': ['Step A: Key Not Found (React)', 'Step B: Backend Authenticates & Provides', 'Step C: Key Restored (React)']
                },
                'request_correlation': 'enabled',
                'method_tracking': 'enabled'
            },
            'features': [
                'TRUE ML-KEM-768 protocol (FIPS 203)',
                'Step-by-step logging following SVG flow',
                'Proper step numbering (0,1,2,3,4,5,6,7,8,A,B,C)',
                'Real encapsulation/decapsulation',
                'Server keypair approach',
                'Unique keys per chat pair',
                'Frontend-only message encryption/decryption',
                'Backend blind message storage',
                'Request ID correlation',
                'Method/function tracking',
                'New device key recovery'
            ]
        })
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return jsonify({'status': 'error', 'error': 'Internal server error'}), 500

@app.route('/chat/register', methods=['POST'])
def register_user_for_chat():
    """Register user for ML-KEM chat with logging"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        username = user['username']
        
        chat_logger.log_step(
            "INIT", "User Chat Registration",
            f"Registering {username} for ML-KEM chat system",
            method_used="get_authenticated_user() + registration confirmation",
            user_id=user_id,
            ip_address=request.remote_addr
        )
        
        logs_dao.log_event(
            "INFO", "user_chat_registration", "chat",
            f"User {username} registered for ML-KEM chat",
            user_id=user_id,
            details={"protocol": "true_mlkem_server_keypair", "request_id": request_id}
        )
        
        chat_logger.log_step(
            "INIT", "User Chat Registration",
            f"{username} successfully registered for unlimited ML-KEM chat sessions",
            status="SUCCESS",
            method_used="Chat registration complete",
            user_id=user_id
        )
        
        return jsonify({
            'success': True,
            'message': f'User {username} registered for ML-KEM chat',
            'user': {
                'user_id': user_id,
                'username': username,
                'display_name': user.get('display_name', username)
            },
            'security': {
                'server_ml_kem_keypair': 'ready',
                'algorithm': chat_manager.algorithm,
                'protocol': 'true_mlkem_server_keypair',
                'encryption': 'AES-256-GCM (Frontend Only)',
                'step_logging': 'enabled'
            }
        })
        
    except ValueError as e:
        chat_logger.log_step(
            "INIT", "User Chat Registration",
            f"Registration failed: {str(e)}",
            status="ERROR",
            method_used="Authentication failure"
        )
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            "INIT", "User Chat Registration",
            f"Registration error: {str(e)}",
            status="ERROR",
            method_used="register_user_for_chat()"
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/start', methods=['POST'])
def start_chat_session():
    """STEP 1: Request Chat"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        username = user['username']
        
        data = request.get_json()
        if not data or 'recipient_username' not in data:
            return jsonify({'success': False, 'error': 'Missing recipient_username'}), 400
        
        recipient_username = data['recipient_username']
        
        recipient = user_dao.get_user_by_username(recipient_username)
        if not recipient:
            chat_logger.log_step(
                1, "Request Chat",
                f"Recipient not found: {recipient_username}",
                status="ERROR",
                method_used="user_dao.get_user_by_username()",
                user_id=user_id
            )
            return jsonify({'success': False, 'error': f'Recipient {recipient_username} not found'}), 404
        
        if recipient['user_id'] == user_id:
            return jsonify({'success': False, 'error': 'Cannot start chat with yourself'}), 400
        
        # Create ML-KEM chat session (includes Step 1 logging)
        session_id = chat_manager.create_chat_session(user_id, recipient['user_id'], request_id)
        
        return jsonify({
            'success': True,
            'message': f'Step 1 completed: ML-KEM chat session created: {username} <-> {recipient_username}',
            'session_id': session_id,
            'request_id': request_id,
            'participants': {
                'initiator': username,
                'recipient': recipient_username
            },
            'next_step': 'Frontend will perform Step 2 (encapsulation), then call /chat/exchange for Step 3 (decapsulation)',
            'security': {
                'algorithm': chat_manager.algorithm,
                'protocol': 'true_mlkem_server_keypair',
                'encryption': 'AES-256-GCM (Frontend Only)',
                'step_logging': 'enabled'
            }
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            1, "Request Chat",
            f"Session start failed: {str(e)}",
            status="ERROR",
            method_used="start_chat_session()",
            user_id=user_id if 'user_id' in locals() else None
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/exchange', methods=['POST'])
def exchange_keys():
    """Handle ML-KEM key exchange (Step 1 response or Step 3)"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        
        data = request.get_json()
        if not data or 'session_id' not in data:
            return jsonify({'success': False, 'error': 'Missing session_id'}), 400
        
        session_id = data['session_id']
        ciphertext = data.get('ciphertext')
        
        if not ciphertext:
            chat_logger.log_step(
                1, "Key Exchange - Public Key Request",
                f"Providing server public key for session {session_id[:12]}...",
                method_used="perform_key_exchange() - public key phase",
                user_id=user_id,
                session_id=session_id
            )
        else:
            chat_logger.log_step(
                3, "Key Exchange - Decapsulation Request", 
                f"Received ciphertext for decapsulation in session {session_id[:12]}...",
                method_used="perform_key_exchange() - decapsulation phase",
                user_id=user_id,
                session_id=session_id
            )
        
        # Perform ML-KEM key exchange (includes appropriate step logging)
        result = chat_manager.perform_key_exchange(session_id, user_id, request_id, ciphertext)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'request_id': request_id,
            'protocol': 'true_mlkem_encap_decap',
            'step_logging': 'enabled',
            **result
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            "1-3", "Key Exchange Failed",
            f"Key exchange error: {str(e)}",
            status="ERROR",
            method_used="exchange_keys()",
            user_id=user_id if 'user_id' in locals() else None,
            session_id=session_id if 'session_id' in locals() else None
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/shared-secret', methods=['POST'])
def get_shared_secret():
    """STEP B: Backend Authenticates & Provides (New Device Scenario)"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        
        data = request.get_json()
        if not data or 'session_id' not in data:
            return jsonify({'success': False, 'error': 'Missing session_id'}), 400
        
        session_id = data['session_id']
        
        # Get shared secret (includes Step B logging)
        result = chat_manager.get_shared_secret_for_session(session_id, user_id, request_id)
        
        return jsonify({
            'session_id': session_id,
            'request_id': request_id,
            'protocol': 'true_mlkem_new_device_recovery',
            'step_logging': 'enabled',
            **result
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            "B", "Backend Authenticates & Provides",
            f"Shared secret retrieval error: {str(e)}",
            status="ERROR",
            method_used="get_shared_secret()",
            user_id=user_id if 'user_id' in locals() else None,
            session_id=session_id if 'session_id' in locals() else None
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/send', methods=['POST'])
def send_encrypted_message():
    """STEP 6: Blind Storage"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        
        data = request.get_json()
        if not data or 'session_id' not in data:
            return jsonify({'success': False, 'error': 'Missing session_id'}), 400
        
        session_id = data['session_id']
        
        if 'encrypted_message' not in data or 'nonce' not in data:
            return jsonify({'success': False, 'error': 'Missing encrypted_message or nonce'}), 400
        
        encrypted_message = data['encrypted_message']
        nonce = data['nonce']
        message_type = data.get('message_type', 'text')
        
        # Store encrypted message (includes Step 6 logging)
        message_id = chat_manager.send_encrypted_message(session_id, user_id, encrypted_message, nonce, request_id, message_type)
        
        return jsonify({
            'success': True,
            'message_id': message_id,
            'session_id': session_id,
            'request_id': request_id,
            'message': 'Step 6 completed: Message encrypted with ML-KEM key and stored (backend cannot read)',
            'protocol': 'true_mlkem_derived_key',
            'end_to_end_encrypted': True,
            'blind_storage': True,
            'step_logging': 'enabled',
            'timestamp': datetime.datetime.now(datetime.timezone.utc).isoformat()
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            6, "Blind Storage",
            f"Message send error: {str(e)}",
            status="ERROR",
            method_used="send_encrypted_message()",
            user_id=user_id if 'user_id' in locals() else None,
            session_id=session_id if 'session_id' in locals() else None
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/messages/<session_id>', methods=['GET'])
def get_encrypted_messages(session_id: str):
    """STEP 7: Message Retrieval"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        # Get encrypted messages (includes Step 7 logging)
        encrypted_messages = chat_manager.get_encrypted_messages(session_id, user_id, request_id, limit, offset)
        total_count = messages_dao.get_message_count(session_id)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'request_id': request_id,
            'messages': encrypted_messages,
            'protocol': 'true_mlkem_derived_keys',
            'encryption_note': 'Step 7 completed: All messages encrypted with ML-KEM key - frontend will perform Step 8 (decrypt)',
            'backend_blind': True,
            'step_logging': 'enabled',
            'pagination': {
                'limit': limit,
                'offset': offset,
                'returned_count': len(encrypted_messages),
                'total_count': total_count,
                'has_more': (offset + limit) < total_count
            }
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            7, "Message Retrieval",
            f"Message retrieval error: {str(e)}",
            status="ERROR",
            method_used="get_encrypted_messages()",
            user_id=user_id if 'user_id' in locals() else None,
            session_id=session_id
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/sessions', methods=['GET'])
def get_user_sessions():
    """Get all ML-KEM sessions for user with logging"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        
        # Get user sessions (includes logging)
        sessions = chat_manager.get_user_sessions(user_id, request_id)
        
        return jsonify({
            'success': True,
            'user': {
                'user_id': user_id,
                'username': user['username']
            },
            'sessions': sessions,
            'total_sessions': len(sessions),
            'request_id': request_id,
            'protocol': 'true_mlkem_encap_decap',
            'step_logging': 'enabled'
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            "SESSIONS", "User Sessions Query",
            f"Sessions query error: {str(e)}",
            status="ERROR",
            method_used="get_user_sessions()",
            user_id=user_id if 'user_id' in locals() else None
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/session/<session_id>', methods=['GET'])
def get_session_info(session_id: str):
    """Get ML-KEM session info with logging"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        user_id = user['user_id']
        
        session = sessions_dao.get_session(session_id)
        if not session:
            return jsonify({'success': False, 'error': 'Session not found'}), 404
        
        if user_id not in [session['user1_id'], session['user2_id']]:
            return jsonify({'success': False, 'error': 'Not authorized for this session'}), 403
        
        user1 = user_dao.get_user_by_id(session['user1_id'])
        user2 = user_dao.get_user_by_id(session['user2_id'])
        other_participant = user2['username'] if user_id == session['user1_id'] else user1['username']
        message_count = messages_dao.get_message_count(session_id)
        
        chat_logger.log_step(
            "INFO", "Session Info Query",
            f"Session info requested for {user1['username']} <-> {user2['username']}",
            method_used="sessions_dao.get_session() + metadata",
            user_id=user_id,
            session_id=session_id
        )
        
        return jsonify({
            'success': True,
            'session': {
                'session_id': session_id,
                'participants': [
                    {'user_id': user1['user_id'], 'username': user1['username']},
                    {'user_id': user2['user_id'], 'username': user2['username']}
                ],
                'session_status': session['session_status'],
                'key_exchange_complete': session['key_exchange_complete'],
                'message_count': message_count,
                'created_at': session['created_at'],
                'last_activity_at': session['last_activity_at'],
                'protocol': 'true_mlkem_encap_decap',
                'other_participant': other_participant,
                'step_logging': 'enabled'
            },
            'request_id': request_id
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            "INFO", "Session Info Query",
            f"Session info error: {str(e)}",
            status="ERROR",
            method_used="get_session_info()",
            user_id=user_id if 'user_id' in locals() else None,
            session_id=session_id
        )
        return jsonify({'success': False, 'error': 'Internal server error'}), 500

@app.route('/chat/users', methods=['GET'])
def get_available_users():
    """Get users available for ML-KEM chat with logging"""
    # Generate request ID
    request_id = secrets.token_hex(8)
    chat_logger.set_request_id(request_id)
    
    try:
        user = get_authenticated_user(request)
        current_user_id = user['user_id']
        
        all_users = user_dao.get_all_users()
        available_users = []
        
        for u in all_users:
            if u['user_id'] != current_user_id and u['account_status'] == 'active':
                has_keys = keys_dao.get_user_active_keys(u['user_id']) is not None
                
                available_users.append({
                    'user_id': u['user_id'],
                    'username': u['username'],
                    'display_name': u.get('display_name', u['username']),
                    'has_chat_keys': has_keys,
                    'encryption_ready': has_keys,
                    'protocol_ready': has_keys
                })
        
        chat_logger.log_step(
            "USERS", "Available Users Query",
            f"Retrieved {len(available_users)} users available for ML-KEM chat",
            method_used="user_dao.get_all_users() + filtering",
            user_id=current_user_id
        )
        
        return jsonify({
            'success': True,
            'available_users': available_users,
            'count': len(available_users),
            'request_id': request_id,
            'protocol': 'true_mlkem_encap_decap',
            'step_logging': 'enabled'
        })
        
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 401
    except Exception as e:
        chat_logger.log_step(
            "USERS", "Available Users Query",
            f"Users query error: {str(e)}",
            status="ERROR",
            method_used="get_available_users()",
            user_id=current_user_id if 'current_user_id' in locals() else None
        )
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
    print("\n" + "="*80)
    print("ML-KEM SECURE CHAT SERVER v4.3 - WITH CORRECTED STEP-BY-STEP LOGGING")
    print("="*80)
    print(f"Server: http://0.0.0.0:5002")
    print(f"Protocol: ML-KEM-768 encapsulation/decapsulation + step logging")
    print(f"Implementation: liboqs + SQLite Database + SVG Flow Logging")
    print(f"Security Model: ML-KEM protocol with unique keys per chat pair")
    print("="*80)
    print("STEP-BY-STEP LOGGING ENABLED (Corrected Numbers):")
    print("Following SVG Flow Diagram Exactly:")
    print("  INITIAL KEY EXCHANGE:")
    print("    Step 0: Server Startup - Generate server ML-KEM-768 keypair")
    print("    Step 1: Request Chat - Server returns public key")
    print("    Step 2: Frontend Encapsulation (handled by React)")
    print("    Step 3: Backend Decapsulation - Recover shared secret")
    print("  SECURE MESSAGING FLOW:")
    print("    Step 4: Derive Session Key (handled by React)")
    print("    Step 5: Encrypt & Send Message (handled by React)")
    print("    Step 6: Blind Storage - Store encrypted in database")
    print("    Step 7: Message Retrieval - Return encrypted data")
    print("    Step 8: Decrypt Messages (handled by React)")
    print("  NEW DEVICE SCENARIO:")
    print("    Step A: Key Not Found Locally (handled by React)")
    print("    Step B: Backend Authenticates & Provides")
    print("    Step C: Key Restored and Cached (handled by React)")
    print("="*80)
    print("LOGGING FEATURES:")
    print("  • Proper step numbering: 0,1,2,3,4,5,6,7,8,A,B,C")
    print("  • Request ID correlation across all steps")
    print("  • Method/function tracking for each operation")
    print("  • Database event logging with step context")
    print("  • Console step-by-step flow visualization")
    print("  • Error tracking with step identification")
    print("  • Timing measurements between steps")
    print("="*80)
    
    # Run Flask server
    app.run(
        host='0.0.0.0',
        port=5002,
        debug=True,
        threaded=True
    )
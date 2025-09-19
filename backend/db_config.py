#!/usr/bin/env python3
"""
ML-KEM Database Configuration and Connection Helper
Provides database connectivity for SQLite with PostgreSQL migration support
"""

import os
import sqlite3
import json
import logging
from typing import Dict, List, Optional, Tuple, Any, Union
from contextlib import contextmanager
from datetime import datetime
import threading
from dataclasses import dataclass

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DatabaseConfig:
    """Database configuration settings."""
    db_type: str = "sqlite"  # "sqlite" or "postgresql"
    sqlite_path: str = ""
    pg_host: str = "localhost"
    pg_port: int = 5432
    pg_database: str = "ml_kem_app"
    pg_username: str = ""
    pg_password: str = ""
    connection_timeout: int = 30
    max_connections: int = 20
    enable_foreign_keys: bool = True
    enable_wal_mode: bool = True  # SQLite only
    
class DatabaseManager:
    """Database manager with SQLite and PostgreSQL support."""
    
    def __init__(self, config: DatabaseConfig):
        self.config = config
        self._connection_pool = {}
        self._pool_lock = threading.Lock()
        self._setup_database()
    
    def _setup_database(self):
        """Initialize database connection and settings."""
        if self.config.db_type == "sqlite":
            self._setup_sqlite()
        elif self.config.db_type == "postgresql":
            self._setup_postgresql()
        else:
            raise ValueError(f"Unsupported database type: {self.config.db_type}")
    
    def _setup_sqlite(self):
        """Setup SQLite-specific configurations."""
        if not os.path.exists(self.config.sqlite_path):
            raise FileNotFoundError(f"SQLite database not found: {self.config.sqlite_path}")
        
        # Test connection
        try:
            with self._get_sqlite_connection() as conn:
                if self.config.enable_foreign_keys:
                    conn.execute("PRAGMA foreign_keys = ON")
                
                if self.config.enable_wal_mode:
                    conn.execute("PRAGMA journal_mode = WAL")
                
                # Optimize SQLite performance
                conn.execute("PRAGMA synchronous = NORMAL")
                conn.execute("PRAGMA cache_size = 10000")
                conn.execute("PRAGMA temp_store = MEMORY")
                
                logger.info("✅ SQLite database connected and configured")
                
        except sqlite3.Error as e:
            logger.error(f"❌ SQLite setup failed: {e}")
            raise
    
    def _setup_postgresql(self):
        """Setup PostgreSQL-specific configurations."""
        try:
            import psycopg2
            from psycopg2 import pool
            
            # Create connection pool
            self._pg_pool = psycopg2.pool.ThreadedConnectionPool(
                1, self.config.max_connections,
                host=self.config.pg_host,
                port=self.config.pg_port,
                database=self.config.pg_database,
                user=self.config.pg_username,
                password=self.config.pg_password,
                connect_timeout=self.config.connection_timeout
            )
            
            logger.info("✅ PostgreSQL connection pool created")
            
        except ImportError:
            raise ImportError("psycopg2 required for PostgreSQL support: pip install psycopg2-binary")
        except Exception as e:
            logger.error(f"❌ PostgreSQL setup failed: {e}")
            raise
    
    def _get_sqlite_connection(self) -> sqlite3.Connection:
        """Get SQLite database connection."""
        conn = sqlite3.connect(
            self.config.sqlite_path,
            timeout=self.config.connection_timeout,
            check_same_thread=False
        )
        
        # Enable row factory for dict-like access
        conn.row_factory = sqlite3.Row
        
        if self.config.enable_foreign_keys:
            conn.execute("PRAGMA foreign_keys = ON")
        
        return conn
    
    @contextmanager
    def get_connection(self):
        """Get database connection with automatic cleanup."""
        if self.config.db_type == "sqlite":
            conn = self._get_sqlite_connection()
            try:
                yield conn
            finally:
                conn.close()
        
        elif self.config.db_type == "postgresql":
            conn = self._pg_pool.getconn()
            try:
                yield conn
            finally:
                self._pg_pool.putconn(conn)
    
    @contextmanager
    def get_transaction(self):
        """Get database connection with transaction management."""
        with self.get_connection() as conn:
            try:
                conn.execute("BEGIN" if self.config.db_type == "postgresql" else "BEGIN TRANSACTION")
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
    
    def execute_query(self, query: str, params: Tuple = ()) -> List[Dict]:
        """Execute SELECT query and return results as list of dictionaries."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            if self.config.db_type == "sqlite":
                # SQLite with row_factory
                return [dict(row) for row in cursor.fetchall()]
            else:
                # PostgreSQL
                columns = [desc[0] for desc in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    def execute_single(self, query: str, params: Tuple = ()) -> Optional[Dict]:
        """Execute SELECT query and return single result or None."""
        results = self.execute_query(query, params)
        return results[0] if results else None
    
    def execute_insert(self, query: str, params: Tuple = ()) -> int:
        """Execute INSERT query and return last row ID."""
        with self.get_transaction() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            if self.config.db_type == "sqlite":
                return cursor.lastrowid
            else:
                # PostgreSQL with RETURNING clause
                if "RETURNING" not in query.upper():
                    # Add RETURNING clause for PostgreSQL
                    query += " RETURNING id"
                    cursor.execute(query, params)
                return cursor.fetchone()[0]
    
    def execute_update(self, query: str, params: Tuple = ()) -> int:
        """Execute UPDATE/DELETE query and return affected row count."""
        with self.get_transaction() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.rowcount
    
    def execute_many(self, query: str, param_list: List[Tuple]) -> int:
        """Execute query with multiple parameter sets."""
        with self.get_transaction() as conn:
            cursor = conn.cursor()
            cursor.executemany(query, param_list)
            return cursor.rowcount

class UserDAO:
    """Data Access Object for user operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def create_user(self, username: str, email: str, password_hash: str, 
                   salt: str, full_name: str = None, display_name: str = None) -> int:
        """Create new user and return user ID."""
        query = """
            INSERT INTO users (username, email, password_hash, salt, full_name, display_name)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        return self.db.execute_insert(query, (username, email, password_hash, salt, full_name, display_name))
    
    def get_user_by_username(self, username: str) -> Optional[Dict]:
        """Get user by username."""
        query = "SELECT * FROM users WHERE username = ? AND account_status = 'active'"
        return self.db.execute_single(query, (username,))
    
    def get_user_by_email(self, email: str) -> Optional[Dict]:
        """Get user by email."""
        query = "SELECT * FROM users WHERE email = ? AND account_status = 'active'"
        return self.db.execute_single(query, (email,))
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict]:
        """Get user by ID."""
        query = "SELECT * FROM users WHERE user_id = ?"
        return self.db.execute_single(query, (user_id,))
    
    def update_last_login(self, user_id: int) -> bool:
        """Update user's last login timestamp."""
        query = "UPDATE users SET last_login_at = datetime('now', 'utc') WHERE user_id = ?"
        return self.db.execute_update(query, (user_id,)) > 0
    
    def increment_failed_logins(self, user_id: int) -> bool:
        """Increment failed login attempts."""
        query = "UPDATE users SET failed_login_attempts = failed_login_attempts + 1 WHERE user_id = ?"
        return self.db.execute_update(query, (user_id,)) > 0
    
    def reset_failed_logins(self, user_id: int) -> bool:
        """Reset failed login attempts to 0."""
        query = "UPDATE users SET failed_login_attempts = 0 WHERE user_id = ?"
        return self.db.execute_update(query, (user_id,)) > 0
    
    def lock_account(self, user_id: int) -> bool:
        """Lock user account."""
        query = "UPDATE users SET account_locked = 1 WHERE user_id = ?"
        return self.db.execute_update(query, (user_id,)) > 0
    
    def get_all_users(self, include_inactive: bool = False) -> List[Dict]:
        """Get all users."""
        query = "SELECT * FROM users"
        if not include_inactive:
            query += " WHERE account_status = 'active'"
        query += " ORDER BY created_at DESC"
        return self.db.execute_query(query)

class UserKeysDAO:
    """Data Access Object for ML-KEM key operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def create_user_keys(self, user_id: int, public_key: bytes, private_key: bytes,
                        algorithm: str = "ML-KEM-768") -> int:
        """Create ML-KEM keypair for user."""
        query = """
            INSERT INTO user_keys (user_id, public_key, private_key, algorithm, key_size)
            VALUES (?, ?, ?, ?, ?)
        """
        key_size = 768 if algorithm == "ML-KEM-768" else 1024
        return self.db.execute_insert(query, (user_id, public_key, private_key, algorithm, key_size))
    
    def get_user_active_keys(self, user_id: int) -> Optional[Dict]:
        """Get user's active ML-KEM keys."""
        query = """
            SELECT * FROM user_keys 
            WHERE user_id = ? AND key_status = 'active'
            ORDER BY created_at DESC
            LIMIT 1
        """
        return self.db.execute_single(query, (user_id,))
    
    def get_public_key(self, user_id: int) -> Optional[bytes]:
        """Get user's public key."""
        keys = self.get_user_active_keys(user_id)
        return keys['public_key'] if keys else None
    
    def get_private_key(self, user_id: int) -> Optional[bytes]:
        """Get user's private key."""
        keys = self.get_user_active_keys(user_id)
        return keys['private_key'] if keys else None
    
    def rotate_keys(self, user_id: int, new_public_key: bytes, new_private_key: bytes) -> bool:
        """Rotate user's ML-KEM keys."""
        with self.db.get_transaction() as conn:
            cursor = conn.cursor()
            
            # Deactivate old keys
            cursor.execute(
                "UPDATE user_keys SET key_status = 'archived' WHERE user_id = ? AND key_status = 'active'",
                (user_id,)
            )
            
            # Create new keys
            cursor.execute("""
                INSERT INTO user_keys (user_id, public_key, private_key, algorithm, key_size)
                VALUES (?, ?, ?, 'ML-KEM-768', 768)
            """, (user_id, new_public_key, new_private_key))
            
            return True

class ChatSessionsDAO:
    """Data Access Object for chat session operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def create_session(self, user1_id: int, user2_id: int, session_id: str) -> bool:
        """Create new chat session."""
        # Ensure consistent user ordering
        if user1_id > user2_id:
            user1_id, user2_id = user2_id, user1_id
        
        query = """
            INSERT INTO chat_sessions (session_id, user1_id, user2_id)
            VALUES (?, ?, ?)
        """
        return self.db.execute_insert(query, (session_id, user1_id, user2_id)) is not None
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get chat session by ID."""
        query = "SELECT * FROM chat_sessions WHERE session_id = ?"
        return self.db.execute_single(query, (session_id,))
    
    def get_user_sessions(self, user_id: int) -> List[Dict]:
        """Get all sessions for a user."""
        query = """
            SELECT cs.*, u1.username as user1_username, u2.username as user2_username
            FROM chat_sessions cs
            JOIN users u1 ON cs.user1_id = u1.user_id
            JOIN users u2 ON cs.user2_id = u2.user_id
            WHERE cs.user1_id = ? OR cs.user2_id = ?
            ORDER BY cs.last_activity_at DESC
        """
        return self.db.execute_query(query, (user_id, user_id))
    
    def update_shared_secret(self, session_id: str, shared_secret: bytes) -> bool:
        """Update session shared secret and mark key exchange complete."""
        query = """
            UPDATE chat_sessions 
            SET shared_secret = ?, key_exchange_complete = 1, key_exchange_completed_at = datetime('now', 'utc')
            WHERE session_id = ?
        """
        return self.db.execute_update(query, (shared_secret, session_id)) > 0
    
    def update_activity(self, session_id: str) -> bool:
        """Update session last activity."""
        query = "UPDATE chat_sessions SET last_activity_at = datetime('now', 'utc') WHERE session_id = ?"
        return self.db.execute_update(query, (session_id,)) > 0

class MessagesDAO:
    """Data Access Object for message operations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def create_message(self, message_id: str, session_id: str, sender_id: int, 
                      recipient_id: int, encrypted_content: bytes, nonce: bytes,
                      message_type: str = "text") -> bool:
        """Create new encrypted message."""
        query = """
            INSERT INTO messages (message_id, session_id, sender_id, recipient_id, 
                                encrypted_content, nonce, message_type)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        return self.db.execute_insert(query, (
            message_id, session_id, sender_id, recipient_id, 
            encrypted_content, nonce, message_type
        )) is not None
    
    def get_session_messages(self, session_id: str, limit: int = 50, offset: int = 0) -> List[Dict]:
        """Get messages for a session with pagination."""
        query = """
            SELECT m.*, u.username as sender_username
            FROM messages m
            JOIN users u ON m.sender_id = u.user_id
            WHERE m.session_id = ? AND m.message_status != 'deleted'
            ORDER BY m.created_at ASC
            LIMIT ? OFFSET ?
        """
        return self.db.execute_query(query, (session_id, limit, offset))
    
    def get_message_count(self, session_id: str) -> int:
        """Get total message count for session."""
        query = "SELECT COUNT(*) as count FROM messages WHERE session_id = ? AND message_status != 'deleted'"
        result = self.db.execute_single(query, (session_id,))
        return result['count'] if result else 0

class SystemLogsDAO:
    """Data Access Object for system logging."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def log_event(self, level: str, event_type: str, component: str, message: str,
                 user_id: int = None, session_id: str = None, details: Dict = None,
                 ip_address: str = None, user_agent: str = None) -> bool:
        """Log system event."""
        query = """
            INSERT INTO system_logs (log_level, event_type, component, message, user_id, 
                                   session_id, details, ip_address, user_agent)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        details_json = json.dumps(details) if details else None
        
        return self.db.execute_insert(query, (
            level, event_type, component, message, user_id, 
            session_id, details_json, ip_address, user_agent
        )) is not None

# Database factory function
def create_database_manager(db_path: str = None) -> DatabaseManager:
    """Create database manager with default configuration."""
    if db_path is None:
        db_path = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v3\backend\database\ml_kem_app.db"
    
    config = DatabaseConfig(
        db_type="sqlite",
        sqlite_path=db_path,
        enable_foreign_keys=True,
        enable_wal_mode=True
    )
    
    return DatabaseManager(config)

# Create DAO instances
def create_dao_instances(db_manager: DatabaseManager) -> Tuple[UserDAO, UserKeysDAO, ChatSessionsDAO, MessagesDAO, SystemLogsDAO]:
    """Create all DAO instances."""
    return (
        UserDAO(db_manager),
        UserKeysDAO(db_manager),
        ChatSessionsDAO(db_manager),
        MessagesDAO(db_manager),
        SystemLogsDAO(db_manager)
    )

# Example usage and testing
if __name__ == "__main__":
    # Test database connection
    db_manager = create_database_manager()
    user_dao, keys_dao, sessions_dao, messages_dao, logs_dao = create_dao_instances(db_manager)
    
    # Test queries
    print("🔧 Testing database connection...")
    
    # Test user queries
    users = user_dao.get_all_users()
    print(f"📊 Found {len(users)} users in database")
    
    if users:
        user = users[0]
        print(f"👤 Sample user: {user['username']} ({user['email']})")
        
        # Test keys
        keys = keys_dao.get_user_active_keys(user['user_id'])
        if keys:
            print(f"🔑 User has ML-KEM keys: {keys['algorithm']}")
        
        # Test sessions
        sessions = sessions_dao.get_user_sessions(user['user_id'])
        print(f"💬 User has {len(sessions)} chat sessions")
    
    # Log test event
    logs_dao.log_event("INFO", "database_test", "system", "Database connection test successful")
    
    print("✅ Database testing completed")
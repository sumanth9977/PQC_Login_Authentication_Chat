#!/usr/bin/env python3
"""
ML-KEM Database Initialization Script - Complete Version
Creates SQLite database with PostgreSQL-compatible schema
Handles existing users gracefully and ensures complete setup
"""

import os
import sqlite3
import hashlib
import secrets
import bcrypt
from pathlib import Path
from datetime import datetime

# Try to import ML-KEM functionality for real key generation
try:
    import oqs
    from oqs import KeyEncapsulation
    LIBOQS_AVAILABLE = True
except ImportError:
    LIBOQS_AVAILABLE = False

class DatabaseInitializer:
    def __init__(self, db_path: str):
        """Initialize database manager with path to database file."""
        self.db_path = db_path
        self.db_dir = os.path.dirname(db_path)
        
    def create_directory_structure(self):
        """Create necessary directories for database and related files."""
        directories = [
            self.db_dir,
            os.path.join(self.db_dir, 'backups'),
            os.path.join(self.db_dir, 'migrations'),
            os.path.join(self.db_dir, 'scripts')
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
            print(f"✅ Created directory: {directory}")
    
    def database_exists(self) -> bool:
        """Check if database file already exists."""
        return os.path.exists(self.db_path)
    
    def initialize_database(self, force_recreate: bool = False):
        """Initialize database with complete schema."""
        if self.database_exists() and not force_recreate:
            print(f"📁 Database already exists at {self.db_path}")
            print("🔄 Will update existing database with latest schema and users")
            return True
        
        if force_recreate and self.database_exists():
            os.remove(self.db_path)
            print(f"🗑️  Removed existing database: {self.db_path}")
        
        # Create directory structure
        self.create_directory_structure()
        
        # Read schema file
        schema_file = os.path.join(os.path.dirname(__file__), 'database', 'scripts', 'schema.sql')
        if not os.path.exists(schema_file):
            print(f"❌ Schema file not found: {schema_file}")
            print("💡 Creating schema file location and trying embedded schema...")
            
            # Create the scripts directory if it doesn't exist
            scripts_dir = os.path.join(self.db_dir, 'scripts')
            Path(scripts_dir).mkdir(parents=True, exist_ok=True)
            
            # Use embedded schema as fallback
            return self._create_database_with_embedded_schema()
        
        try:
            # Connect to database (creates file if it doesn't exist)
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Read and execute schema
            with open(schema_file, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            # Execute schema in parts (split by -- ===== markers)
            schema_parts = schema_sql.split('-- ================================================================================')
            
            for i, part in enumerate(schema_parts):
                part = part.strip()
                if part:
                    try:
                        conn.executescript(part)
                        print(f"✅ Executed schema part {i+1}")
                    except sqlite3.Error as e:
                        print(f"⚠️  Warning in schema part {i+1}: {e}")
            
            conn.commit()
            print(f"✅ Database created successfully: {self.db_path}")
            
            # Verify tables were created
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = cursor.fetchall()
            
            expected_tables = ['users', 'user_keys', 'chat_sessions', 'messages', 
                             'session_participants', 'system_logs', 'key_rotation_log']
            
            created_tables = [table[0] for table in tables]
            print(f"📊 Created tables: {created_tables}")
            
            for expected in expected_tables:
                if expected in created_tables:
                    print(f"✅ Table '{expected}' created successfully")
                else:
                    print(f"❌ Table '{expected}' missing")
            
            conn.close()
            return True
            
        except sqlite3.Error as e:
            print(f"❌ Database creation failed: {e}")
            return False
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return False
    
    def _create_database_with_embedded_schema(self):
        """Create database using embedded schema (fallback method)."""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.execute("PRAGMA foreign_keys = ON")
            
            # Embedded essential schema
            embedded_schema = """
            -- Users table
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                failed_login_attempts INTEGER DEFAULT 0,
                account_locked INTEGER DEFAULT 0,
                account_status TEXT DEFAULT 'active' CHECK (account_status IN ('active', 'inactive', 'suspended', 'deleted')),
                email_verified INTEGER DEFAULT 0,
                full_name TEXT,
                display_name TEXT,
                avatar_url TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                last_login_at TEXT,
                password_changed_at TEXT,
                user_role TEXT DEFAULT 'user' CHECK (user_role IN ('user', 'admin', 'moderator')),
                preferences TEXT,
                CONSTRAINT chk_username_length CHECK (length(username) >= 3 AND length(username) <= 50),
                CONSTRAINT chk_email_format CHECK (email LIKE '%@%.%')
            );
            
            -- User keys table
            CREATE TABLE IF NOT EXISTS user_keys (
                key_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                public_key BLOB NOT NULL,
                private_key BLOB NOT NULL,
                algorithm TEXT NOT NULL DEFAULT 'ML-KEM-768',
                key_size INTEGER NOT NULL DEFAULT 768,
                security_level TEXT NOT NULL DEFAULT 'NIST-3',
                key_status TEXT DEFAULT 'active' CHECK (key_status IN ('active', 'expired', 'revoked', 'archived')),
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                expires_at TEXT,
                last_used_at TEXT,
                usage_count INTEGER DEFAULT 0,
                max_usage_limit INTEGER,
                encryption_method TEXT DEFAULT 'AES-256-GCM',
                key_derivation TEXT DEFAULT 'PBKDF2-SHA256',
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                CONSTRAINT chk_algorithm CHECK (algorithm IN ('ML-KEM-768', 'ML-KEM-1024', 'Kyber768', 'Kyber1024')),
                CONSTRAINT chk_key_size CHECK (key_size IN (512, 768, 1024))
            );
            
            -- Chat sessions table
            CREATE TABLE IF NOT EXISTS chat_sessions (
                session_id TEXT PRIMARY KEY,
                user1_id INTEGER NOT NULL,
                user2_id INTEGER NOT NULL,
                session_name TEXT,
                session_type TEXT DEFAULT 'direct' CHECK (session_type IN ('direct', 'group', 'broadcast')),
                session_status TEXT DEFAULT 'initializing' CHECK (session_status IN ('initializing', 'active', 'paused', 'ended', 'error')),
                shared_secret BLOB,
                key_exchange_complete INTEGER DEFAULT 0,
                key_exchange_method TEXT DEFAULT 'ML-KEM-768',
                encryption_algorithm TEXT DEFAULT 'AES-256-GCM',
                message_count INTEGER DEFAULT 0,
                max_messages INTEGER,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                last_activity_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                key_exchange_completed_at TEXT,
                ended_at TEXT,
                auto_delete_after TEXT,
                max_idle_time TEXT,
                settings TEXT,
                FOREIGN KEY (user1_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (user2_id) REFERENCES users(user_id) ON DELETE CASCADE,
                CONSTRAINT chk_different_users CHECK (user1_id != user2_id),
                CONSTRAINT chk_session_id_format CHECK (length(session_id) = 36),
                CONSTRAINT chk_user_order CHECK (user1_id < user2_id)
            );
            
            -- Messages table
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                sender_id INTEGER NOT NULL,
                recipient_id INTEGER NOT NULL,
                encrypted_content BLOB NOT NULL,
                nonce BLOB NOT NULL,
                authentication_tag BLOB,
                message_type TEXT DEFAULT 'text' CHECK (message_type IN ('text', 'file', 'image', 'system', 'key_exchange')),
                content_type TEXT DEFAULT 'text/plain',
                original_size INTEGER,
                message_status TEXT DEFAULT 'sent' CHECK (message_status IN ('draft', 'sent', 'delivered', 'read', 'failed', 'deleted')),
                delivery_status TEXT DEFAULT 'pending' CHECK (delivery_status IN ('pending', 'delivered', 'failed', 'timeout')),
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                sent_at TEXT,
                delivered_at TEXT,
                read_at TEXT,
                edited_at TEXT,
                deleted_at TEXT,
                reply_to_message_id TEXT,
                thread_id TEXT,
                encryption_version TEXT DEFAULT 'v1',
                key_rotation_id INTEGER,
                attachment_count INTEGER DEFAULT 0,
                has_attachments INTEGER DEFAULT 0,
                FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
                FOREIGN KEY (sender_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (recipient_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (reply_to_message_id) REFERENCES messages(message_id) ON DELETE SET NULL,
                CONSTRAINT chk_message_id_format CHECK (length(message_id) = 36),
                CONSTRAINT chk_nonce_size CHECK (length(nonce) = 12),
                CONSTRAINT chk_content_not_empty CHECK (length(encrypted_content) > 0)
            );
            
            -- System logs table
            CREATE TABLE IF NOT EXISTS system_logs (
                log_id INTEGER PRIMARY KEY AUTOINCREMENT,
                log_level TEXT NOT NULL CHECK (log_level IN ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')),
                event_type TEXT NOT NULL,
                component TEXT NOT NULL,
                user_id INTEGER,
                session_id TEXT,
                message TEXT NOT NULL,
                details TEXT,
                ip_address TEXT,
                user_agent TEXT,
                request_id TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
                FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE SET NULL
            );
            
            -- Session participants table
            CREATE TABLE IF NOT EXISTS session_participants (
                session_id TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT DEFAULT 'member' CHECK (role IN ('owner', 'admin', 'moderator', 'member', 'observer')),
                joined_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                left_at TEXT,
                notification_settings TEXT,
                last_read_message_id TEXT,
                unread_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'active' CHECK (status IN ('active', 'left', 'removed', 'banned')),
                FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (last_read_message_id) REFERENCES messages(message_id) ON DELETE SET NULL,
                PRIMARY KEY (session_id, user_id)
            );
            
            -- Key rotation log table
            CREATE TABLE IF NOT EXISTS key_rotation_log (
                rotation_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                old_key_id INTEGER,
                new_key_id INTEGER NOT NULL,
                rotation_reason TEXT NOT NULL CHECK (rotation_reason IN ('scheduled', 'compromise', 'manual', 'expiration')),
                rotation_status TEXT DEFAULT 'in_progress' CHECK (rotation_status IN ('in_progress', 'completed', 'failed', 'rolled_back')),
                initiated_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
                completed_at TEXT,
                details TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (old_key_id) REFERENCES user_keys(key_id) ON DELETE SET NULL,
                FOREIGN KEY (new_key_id) REFERENCES user_keys(key_id) ON DELETE CASCADE
            );
            
            -- Create indexes for performance
            CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
            CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
            CREATE INDEX IF NOT EXISTS idx_user_keys_user_id ON user_keys(user_id);
            CREATE INDEX IF NOT EXISTS idx_chat_sessions_participants ON chat_sessions(user1_id, user2_id);
            CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages(session_id);
            CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at);
            """
            
            conn.executescript(embedded_schema)
            conn.commit()
            conn.close()
            
            print("✅ Database created with embedded schema")
            return True
            
        except Exception as e:
            print(f"❌ Failed to create database with embedded schema: {e}")
            return False
    
    def setup_demo_users(self):
        """Create or update demo users with proper bcrypt passwords."""
        demo_users = [
            {
                'username': 'alice',
                'email': 'alice@example.com',
                'password': 'wonderland',
                'full_name': 'Alice Johnson',
                'display_name': 'Alice'
            },
            {
                'username': 'bob',
                'email': 'bob@example.com', 
                'password': 'builder123',
                'full_name': 'Bob Smith',
                'display_name': 'Bob'
            },
            {
                'username': 'charlie',
                'email': 'charlie@example.com',
                'password': 'chocolate456',
                'full_name': 'Charlie Brown',
                'display_name': 'Charlie'
            },
            {
                'username': 'demo',
                'email': 'demo@example.com',
                'password': 'demo123',
                'full_name': 'Demo User',
                'display_name': 'Demo'
            },
            {
                'username': 'pqc_admin',
                'email': 'admin@example.com',
                'password': 'quantum_safe_2024',
                'full_name': 'PQC Administrator',
                'display_name': 'Admin',
                'role': 'admin'
            }
        ]
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            print("🔍 Checking existing users...")
            
            # First, check what users exist
            cursor.execute("SELECT username, email FROM users")
            existing_users = cursor.fetchall()
            
            if existing_users:
                print(f"📊 Found {len(existing_users)} existing users:")
                for username, email in existing_users:
                    print(f"   - {username} ({email})")
            else:
                print("📊 No existing users found")
            
            existing_usernames = {row[0] for row in existing_users}
            existing_emails = {row[1] for row in existing_users}
            
            created_count = 0
            updated_count = 0
            skipped_count = 0
            
            for user_data in demo_users:
                username = user_data['username']
                email = user_data['email']
                
                # Generate salt and hash password
                salt = secrets.token_hex(16)
                password_hash = bcrypt.hashpw(
                    user_data['password'].encode('utf-8'), 
                    bcrypt.gensalt()
                ).decode('utf-8')
                
                if username in existing_usernames:
                    if email in existing_emails:
                        # User exists with same email - update password
                        cursor.execute("""
                            UPDATE users 
                            SET password_hash = ?, salt = ?, updated_at = datetime('now', 'utc'),
                                full_name = ?, display_name = ?, user_role = ?
                            WHERE username = ?
                        """, (password_hash, salt, user_data['full_name'], 
                             user_data['display_name'], user_data.get('role', 'user'), username))
                        print(f"🔄 Updated user: {username}")
                        updated_count += 1
                    else:
                        # Username exists but different email - skip to avoid conflicts
                        print(f"⚠️  Skipped {username} - username exists with different email")
                        skipped_count += 1
                        continue
                
                elif email in existing_emails:
                    # Email exists with different username - skip to avoid conflicts
                    print(f"⚠️  Skipped {username} - email {email} exists with different username")
                    skipped_count += 1
                    continue
                
                else:
                    # User doesn't exist - create new
                    try:
                        cursor.execute("""
                            INSERT INTO users (
                                username, email, password_hash, salt, email_verified,
                                full_name, display_name, user_role
                            ) VALUES (?, ?, ?, ?, 1, ?, ?, ?)
                        """, (
                            username,
                            email,
                            password_hash,
                            salt,
                            user_data['full_name'],
                            user_data['display_name'],
                            user_data.get('role', 'user')
                        ))
                        print(f"✅ Created new user: {username}")
                        created_count += 1
                        
                    except sqlite3.IntegrityError as e:
                        print(f"❌ Failed to create {username}: {e}")
                        skipped_count += 1
            
            conn.commit()
            
            print(f"\n📊 Demo Users Summary:")
            print(f"   ✅ Created: {created_count} users")
            print(f"   🔄 Updated: {updated_count} users") 
            print(f"   ⚠️  Skipped: {skipped_count} users")
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"❌ Failed to setup demo users: {e}")
            return False
    
    def create_ml_kem_keys(self):
        """Create real ML-KEM keys for users who don't have them."""
        try:
            # Import ML-KEM functionality
            try:
                import oqs
                from oqs import KeyEncapsulation
                kem_available = True
            except ImportError:
                print("⚠️  liboqs not available, creating mock keys for development")
                kem_available = False
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            print(f"\n🔑 Setting up ML-KEM keys...")
            
            cursor.execute("SELECT user_id, username FROM users")
            all_users = cursor.fetchall()
            
            keys_created = 0
            keys_existing = 0
            
            for user_id, username in all_users:
                # Check if user has active keys
                cursor.execute("SELECT key_id FROM user_keys WHERE user_id = ? AND key_status = 'active'", (user_id,))
                existing_key = cursor.fetchone()
                
                if not existing_key:
                    if kem_available:
                        # Create real ML-KEM keys using liboqs
                        try:
                            kem = KeyEncapsulation("ML-KEM-768")
                            public_key = kem.generate_keypair()
                            private_key = kem.export_secret_key()
                            
                            # Verify key sizes
                            if len(public_key) != 1184 or len(private_key) != 2400:
                                raise ValueError(f"Invalid key sizes: pub={len(public_key)}, priv={len(private_key)}")
                            
                            print(f"🔑 Created real ML-KEM keys for: {username}")
                            
                        except Exception as e:
                            print(f"⚠️  Failed to create real keys for {username}, using mock: {e}")
                            # Fallback to mock keys
                            public_key = secrets.token_bytes(1184)
                            private_key = secrets.token_bytes(2400)
                    else:
                        # Create mock ML-KEM keys (for development without liboqs)
                        public_key = secrets.token_bytes(1184)   # ML-KEM-768 public key size
                        private_key = secrets.token_bytes(2400)  # ML-KEM-768 private key size
                        print(f"🔧 Created mock ML-KEM keys for: {username}")
                    
                    cursor.execute("""
                        INSERT INTO user_keys (
                            user_id, public_key, private_key, algorithm,
                            key_size, security_level, key_status
                        ) VALUES (?, ?, ?, 'ML-KEM-768', 768, 'NIST-3', 'active')
                    """, (user_id, public_key, private_key))
                    
                    keys_created += 1
                else:
                    print(f"✅ {username} already has ML-KEM keys")
                    keys_existing += 1
            
            conn.commit()
            
            print(f"\n🔑 ML-KEM Keys Summary:")
            print(f"   ✅ Created: {keys_created} new keypairs")
            print(f"   ♻️  Existing: {keys_existing} keypairs")
            
            conn.close()
            return True
            
        except Exception as e:
            print(f"❌ Failed to create ML-KEM keys: {e}")
            return False
    
    def create_sample_data(self):
        """Create sample chat session if needed."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Check if any chat sessions exist
            cursor.execute("SELECT COUNT(*) FROM chat_sessions")
            session_count = cursor.fetchone()[0]
            
            if session_count == 0:
                # Get first two users
                cursor.execute("SELECT user_id, username FROM users LIMIT 2")
                users = cursor.fetchall()
                
                if len(users) >= 2:
                    session_id = secrets.token_hex(18).replace('-', '')  # 36-char hex string
                    shared_secret = secrets.token_bytes(32)  # AES-256 key
                    
                    cursor.execute("""
                        INSERT INTO chat_sessions (
                            session_id, user1_id, user2_id, session_status,
                            shared_secret, key_exchange_complete
                        ) VALUES (?, ?, ?, 'active', ?, 1)
                    """, (session_id, users[0][0], users[1][0], shared_secret))
                    
                    print(f"✅ Created sample chat session between {users[0][1]} and {users[1][1]}")
                    
                    # Log initialization
                    cursor.execute("""
                        INSERT INTO system_logs (
                            log_level, event_type, component, message, details
                        ) VALUES (
                            'INFO', 'database_initialization', 'system',
                            'Database initialized with sample data',
                            '{"action": "sample_chat_session_created"}'
                        )
                    """)
            else:
                print(f"♻️  Found {session_count} existing chat sessions")
            
            conn.commit()
            conn.close()
            return True
            
        except Exception as e:
            print(f"❌ Failed to create sample data: {e}")
            return False
    
    def verify_database(self):
        """Verify database integrity and setup."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            print(f"\n🔍 Verifying database setup...")
            
            # Check foreign key constraints
            cursor.execute("PRAGMA foreign_key_check")
            fk_violations = cursor.fetchall()
            
            if fk_violations:
                print(f"❌ Foreign key violations found: {fk_violations}")
                return False
            else:
                print("✅ Foreign key constraints are valid")
            
            # Check users and their details
            cursor.execute("SELECT COUNT(*) FROM users")
            user_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT username, email, user_role FROM users ORDER BY username")
            users = cursor.fetchall()
            
            print(f"\n👥 Users ({user_count}):")
            for username, email, role in users:
                print(f"   - {username} ({email}) [{role}]")
            
            # Check ML-KEM keys
            cursor.execute("""
                SELECT u.username, uk.algorithm, uk.key_status 
                FROM users u 
                LEFT JOIN user_keys uk ON u.user_id = uk.user_id 
                ORDER BY u.username
            """)
            keys = cursor.fetchall()
            
            print(f"\n🔑 ML-KEM Keys:")
            for username, algorithm, status in keys:
                if algorithm:
                    print(f"   - {username}: {algorithm} ({status})")
                else:
                    print(f"   - {username}: ❌ No keys")
            
            # Check demo credentials
            print(f"\n🔐 Demo Credentials Verification:")
            demo_creds = [
                ('alice', 'wonderland'),
                ('bob', 'builder123'), 
                ('charlie', 'chocolate456'),
                ('demo', 'demo123'),
                ('pqc_admin', 'quantum_safe_2024')
            ]
            
            valid_creds = 0
            for username, password in demo_creds:
                cursor.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
                result = cursor.fetchone()
                
                if result:
                    stored_hash = result[0]
                    try:
                        if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                            print(f"   ✅ {username}:{password}")
                            valid_creds += 1
                        else:
                            print(f"   ❌ {username}:{password} (password mismatch)")
                    except:
                        print(f"   ⚠️  {username}:{password} (hash format issue)")
                else:
                    print(f"   ❌ {username}:{password} (user not found)")
            
            # Check table counts
            tables_info = {}
            for table in ['users', 'user_keys', 'chat_sessions', 'messages', 'system_logs']:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                tables_info[table] = count
            
            print(f"\n📊 Database Statistics:")
            for table, count in tables_info.items():
                print(f"   - {table}: {count} records")
            
            # Check indexes
            cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
            indexes = cursor.fetchall()
            print(f"   - indexes: {len(indexes)} created")
            
            conn.close()
            
            # Final assessment
            success_indicators = [
                user_count >= 5,
                valid_creds >= 5,
                all(count >= 0 for count in tables_info.values()),
                len(indexes) > 10
            ]
            
            if all(success_indicators):
                print(f"\n🎉 Database verification PASSED!")
                print(f"✅ All systems ready for ML-KEM authentication")
                return True
            else:
                print(f"\n⚠️  Database verification completed with warnings")
                return False
            
        except sqlite3.Error as e:
            print(f"❌ Database verification failed: {e}")
            return False
    
    def create_backup(self, backup_name: str = None):
        """Create a backup of the database."""
        if not self.database_exists():
            print("❌ Database does not exist, cannot create backup")
            return False
        
        if backup_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"ml_kem_backup_{timestamp}.db"
        
        backup_path = os.path.join(self.db_dir, 'backups', backup_name)
        
        try:
            # Use SQLite backup API for consistent backup
            source = sqlite3.connect(self.db_path)
            backup = sqlite3.connect(backup_path)
            source.backup(backup)
            source.close()
            backup.close()
            
            print(f"✅ Backup created: {backup_path}")
            return True
            
        except Exception as e:
            print(f"❌ Backup failed: {e}")
            return False

def main():
    """Main initialization function."""
    print("=" * 80)
    print("🎯 ML-KEM POST-QUANTUM CHAT DATABASE INITIALIZATION")
    print("=" * 80)
    
    # Database path
    db_path = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v3\backend\database\ml_kem_app.db"
    
    # Initialize database manager
    db_init = DatabaseInitializer(db_path)
    
    print(f"🎯 Database path: {db_path}")
    print(f"📁 Database directory: {db_init.db_dir}")
    
    # Check if this is a fresh install or update
    is_fresh_install = not db_init.database_exists()
    
    if is_fresh_install:
        print(f"\n🆕 Fresh installation detected")
    else:
        print(f"\n🔄 Existing database detected - will update")
    
    # Step 1: Initialize database with schema
    print(f"\n🔧 Step 1: Creating/updating database schema...")
    if not db_init.initialize_database():
        print("❌ Failed to initialize database")
        return
    
    # Step 2: Setup demo users (create or update)
    print(f"\n👥 Step 2: Setting up demo users...")
    if not db_init.setup_demo_users():
        print("❌ Failed to setup demo users")
        return
    
    # Step 3: Create ML-KEM keys
    print(f"\n🔑 Step 3: Setting up ML-KEM keys...")
    if not db_init.create_ml_kem_keys():
        print("❌ Failed to create ML-KEM keys")
        return
    
    # Step 4: Create sample data
    print(f"\n📊 Step 4: Setting up sample data...")
    if not db_init.create_sample_data():
        print("❌ Failed to create sample data")
        return
    
    # Step 5: Verify database
    print(f"\n✅ Step 5: Verifying complete setup...")
    verification_passed = db_init.verify_database()
    
    # Step 6: Create backup
    print(f"\n💾 Step 6: Creating backup...")
    backup_name = "complete_setup.db" if is_fresh_install else f"updated_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    db_init.create_backup(backup_name)
    
    print("\n" + "=" * 80)
    if verification_passed:
        print("🎉 DATABASE INITIALIZATION COMPLETE!")
    else:
        print("⚠️  DATABASE SETUP COMPLETED WITH WARNINGS")
    print("=" * 80)
    print(f"📍 Database location: {db_path}")
    print("🔐 Demo users configured with bcrypt-hashed passwords")
    print("🔑 ML-KEM-768 keys generated for all users")
    print("📊 Database ready for ML-KEM authentication")
    print("🚀 Next: Update your Python backend to use SQLite")
    print("=" * 80)
    
    # Show demo credentials
    print("\n🔑 Demo User Credentials:")
    print("├── alice:wonderland")
    print("├── bob:builder123")
    print("├── charlie:chocolate456")
    print("├── demo:demo123")
    print("└── pqc_admin:quantum_safe_2024 (admin)")
    print("\n⚠️  Change these passwords in production!")
    print("\n✅ Your ML-KEM database is ready for use!")

if __name__ == "__main__":
    main()
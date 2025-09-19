-- ================================================================================
-- ML-KEM Post-Quantum Chat Application Database Schema
-- SQLite Implementation with PostgreSQL Migration Compatibility
-- ================================================================================

-- Enable foreign key constraints in SQLite
PRAGMA foreign_keys = ON;

-- ================================================================================
-- TABLE: users
-- Purpose: User authentication and profile management
-- ================================================================================
CREATE TABLE users (
    -- Primary key (PostgreSQL: will use SERIAL/BIGSERIAL)
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Authentication fields
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    
    -- Security fields
    failed_login_attempts INTEGER DEFAULT 0,
    account_locked INTEGER DEFAULT 0, -- 0=false, 1=true (PostgreSQL: BOOLEAN)
    account_status TEXT DEFAULT 'active' CHECK (account_status IN ('active', 'inactive', 'suspended', 'deleted')),
    email_verified INTEGER DEFAULT 0, -- 0=false, 1=true (PostgreSQL: BOOLEAN)
    
    -- Profile fields
    full_name TEXT,
    display_name TEXT,
    avatar_url TEXT,
    
    -- Timestamps (PostgreSQL: TIMESTAMP WITH TIME ZONE)
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    last_login_at TEXT,
    password_changed_at TEXT,
    
    -- Metadata
    user_role TEXT DEFAULT 'user' CHECK (user_role IN ('user', 'admin', 'moderator')),
    preferences TEXT, -- JSON string (PostgreSQL: JSONB)
    
    -- Constraints
    CONSTRAINT chk_username_length CHECK (length(username) >= 3 AND length(username) <= 50),
    CONSTRAINT chk_email_format CHECK (email LIKE '%@%.%')
);

-- ================================================================================
-- TABLE: user_keys
-- Purpose: ML-KEM-768 keypairs for post-quantum cryptography
-- ================================================================================
CREATE TABLE user_keys (
    -- Primary key
    key_id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Foreign key to users
    user_id INTEGER NOT NULL,
    
    -- ML-KEM key data (BLOB for binary data)
    public_key BLOB NOT NULL,      -- 1184 bytes for ML-KEM-768
    private_key BLOB NOT NULL,     -- 2400 bytes for ML-KEM-768 (encrypted at rest)
    
    -- Key metadata
    algorithm TEXT NOT NULL DEFAULT 'ML-KEM-768',
    key_size INTEGER NOT NULL DEFAULT 768,
    security_level TEXT NOT NULL DEFAULT 'NIST-3',
    
    -- Key lifecycle
    key_status TEXT DEFAULT 'active' CHECK (key_status IN ('active', 'expired', 'revoked', 'archived')),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    expires_at TEXT, -- NULL for non-expiring keys
    last_used_at TEXT,
    
    -- Security fields
    usage_count INTEGER DEFAULT 0,
    max_usage_limit INTEGER, -- NULL for unlimited
    
    -- Encryption metadata (for private key encryption)
    encryption_method TEXT DEFAULT 'AES-256-GCM',
    key_derivation TEXT DEFAULT 'PBKDF2-SHA256',
    
    -- Foreign key constraint
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    
    -- Constraints
    CONSTRAINT chk_algorithm CHECK (algorithm IN ('ML-KEM-768', 'ML-KEM-1024', 'Kyber768', 'Kyber1024')),
    CONSTRAINT chk_key_size CHECK (key_size IN (512, 768, 1024))
);

-- ================================================================================
-- TABLE: chat_sessions
-- Purpose: Secure chat sessions between users with ML-KEM key exchange
-- ================================================================================
CREATE TABLE chat_sessions (
    -- Primary key
    session_id TEXT PRIMARY KEY, -- UUID format (PostgreSQL: UUID type)
    
    -- Participants
    user1_id INTEGER NOT NULL,
    user2_id INTEGER NOT NULL,
    
    -- Session metadata
    session_name TEXT, -- Optional custom name
    session_type TEXT DEFAULT 'direct' CHECK (session_type IN ('direct', 'group', 'broadcast')),
    session_status TEXT DEFAULT 'initializing' CHECK (session_status IN ('initializing', 'active', 'paused', 'ended', 'error')),
    
    -- ML-KEM key exchange data
    shared_secret BLOB,           -- Encrypted shared secret (32 bytes)
    key_exchange_complete INTEGER DEFAULT 0, -- 0=false, 1=true
    key_exchange_method TEXT DEFAULT 'ML-KEM-768',
    
    -- Session security
    encryption_algorithm TEXT DEFAULT 'AES-256-GCM',
    message_count INTEGER DEFAULT 0,
    max_messages INTEGER, -- NULL for unlimited
    
    -- Timestamps
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    last_activity_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    key_exchange_completed_at TEXT,
    ended_at TEXT,
    
    -- Session settings
    auto_delete_after TEXT, -- ISO duration format (PostgreSQL: INTERVAL)
    max_idle_time TEXT,     -- ISO duration format
    settings TEXT,          -- JSON string for session-specific settings
    
    -- Foreign key constraints
    FOREIGN KEY (user1_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (user2_id) REFERENCES users(user_id) ON DELETE CASCADE,
    
    -- Constraints
    CONSTRAINT chk_different_users CHECK (user1_id != user2_id),
    CONSTRAINT chk_session_id_format CHECK (length(session_id) = 36), -- UUID format
    CONSTRAINT chk_user_order CHECK (user1_id < user2_id) -- Consistent ordering
);

-- ================================================================================
-- TABLE: messages
-- Purpose: Encrypted messages within chat sessions
-- ================================================================================
CREATE TABLE messages (
    -- Primary key
    message_id TEXT PRIMARY KEY, -- UUID format
    
    -- Session and sender
    session_id TEXT NOT NULL,
    sender_id INTEGER NOT NULL,
    recipient_id INTEGER NOT NULL, -- For direct messages
    
    -- Message content (encrypted)
    encrypted_content BLOB NOT NULL,
    nonce BLOB NOT NULL,           -- AES-GCM nonce (12 bytes)
    authentication_tag BLOB,       -- AES-GCM tag (16 bytes) - may be included in encrypted_content
    
    -- Message metadata
    message_type TEXT DEFAULT 'text' CHECK (message_type IN ('text', 'file', 'image', 'system', 'key_exchange')),
    content_type TEXT DEFAULT 'text/plain',
    original_size INTEGER,         -- Size before encryption
    
    -- Message status
    message_status TEXT DEFAULT 'sent' CHECK (message_status IN ('draft', 'sent', 'delivered', 'read', 'failed', 'deleted')),
    delivery_status TEXT DEFAULT 'pending' CHECK (delivery_status IN ('pending', 'delivered', 'failed', 'timeout')),
    
    -- Timestamps
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    sent_at TEXT,
    delivered_at TEXT,
    read_at TEXT,
    edited_at TEXT,
    deleted_at TEXT,
    
    -- Message threading and replies
    reply_to_message_id TEXT,      -- For threaded conversations
    thread_id TEXT,                -- For grouping related messages
    
    -- Encryption metadata
    encryption_version TEXT DEFAULT 'v1',
    key_rotation_id INTEGER,       -- For key rotation tracking
    
    -- Attachments and rich content
    attachment_count INTEGER DEFAULT 0,
    has_attachments INTEGER DEFAULT 0,
    
    -- Foreign key constraints
    FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (recipient_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (reply_to_message_id) REFERENCES messages(message_id) ON DELETE SET NULL,
    
    -- Constraints
    CONSTRAINT chk_message_id_format CHECK (length(message_id) = 36),
    CONSTRAINT chk_nonce_size CHECK (length(nonce) = 12),
    CONSTRAINT chk_content_not_empty CHECK (length(encrypted_content) > 0)
);

-- ================================================================================
-- TABLE: session_participants (for future group chat support)
-- Purpose: Many-to-many relationship for group chat sessions
-- ================================================================================
CREATE TABLE session_participants (
    -- Composite primary key
    session_id TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    
    -- Participant metadata
    role TEXT DEFAULT 'member' CHECK (role IN ('owner', 'admin', 'moderator', 'member', 'observer')),
    joined_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    left_at TEXT,
    
    -- Participant settings
    notification_settings TEXT, -- JSON for user-specific notification preferences
    last_read_message_id TEXT,
    unread_count INTEGER DEFAULT 0,
    
    -- Status
    status TEXT DEFAULT 'active' CHECK (status IN ('active', 'left', 'removed', 'banned')),
    
    -- Foreign key constraints
    FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (last_read_message_id) REFERENCES messages(message_id) ON DELETE SET NULL,
    
    -- Primary key
    PRIMARY KEY (session_id, user_id)
);

-- ================================================================================
-- TABLE: system_logs
-- Purpose: Security and audit logging
-- ================================================================================
CREATE TABLE system_logs (
    -- Primary key
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Log metadata
    log_level TEXT NOT NULL CHECK (log_level IN ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')),
    event_type TEXT NOT NULL,
    component TEXT NOT NULL, -- 'auth', 'chat', 'ml-kem', 'system'
    
    -- Event data
    user_id INTEGER,
    session_id TEXT,
    message TEXT NOT NULL,
    details TEXT, -- JSON string for structured data
    
    -- Network and security context
    ip_address TEXT,
    user_agent TEXT,
    request_id TEXT,
    
    -- Timestamps
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    
    -- Foreign keys (optional)
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE SET NULL
);

-- ================================================================================
-- TABLE: key_rotation_log
-- Purpose: Track ML-KEM key rotation for security auditing
-- ================================================================================
CREATE TABLE key_rotation_log (
    -- Primary key
    rotation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    
    -- Key information
    user_id INTEGER NOT NULL,
    old_key_id INTEGER,
    new_key_id INTEGER NOT NULL,
    
    -- Rotation metadata
    rotation_reason TEXT NOT NULL CHECK (rotation_reason IN ('scheduled', 'compromise', 'manual', 'expiration')),
    rotation_status TEXT DEFAULT 'in_progress' CHECK (rotation_status IN ('in_progress', 'completed', 'failed', 'rolled_back')),
    
    -- Timestamps
    initiated_at TEXT NOT NULL DEFAULT (datetime('now', 'utc')),
    completed_at TEXT,
    
    -- Details
    details TEXT, -- JSON for additional information
    
    -- Foreign key constraints
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (old_key_id) REFERENCES user_keys(key_id) ON DELETE SET NULL,
    FOREIGN KEY (new_key_id) REFERENCES user_keys(key_id) ON DELETE CASCADE
);

-- ================================================================================
-- INDEXES for Performance (SQLite and PostgreSQL compatible)
-- ================================================================================

-- Users table indexes
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_status ON users(account_status);
CREATE INDEX idx_users_created_at ON users(created_at);
CREATE INDEX idx_users_last_login ON users(last_login_at);

-- User keys table indexes
CREATE INDEX idx_user_keys_user_id ON user_keys(user_id);
CREATE INDEX idx_user_keys_status ON user_keys(key_status);
CREATE INDEX idx_user_keys_algorithm ON user_keys(algorithm);
CREATE INDEX idx_user_keys_created_at ON user_keys(created_at);

-- Chat sessions table indexes
CREATE INDEX idx_chat_sessions_user1 ON chat_sessions(user1_id);
CREATE INDEX idx_chat_sessions_user2 ON chat_sessions(user2_id);
CREATE INDEX idx_chat_sessions_status ON chat_sessions(session_status);
CREATE INDEX idx_chat_sessions_created_at ON chat_sessions(created_at);
CREATE INDEX idx_chat_sessions_last_activity ON chat_sessions(last_activity_at);
CREATE INDEX idx_chat_sessions_participants ON chat_sessions(user1_id, user2_id);

-- Messages table indexes
CREATE INDEX idx_messages_session_id ON messages(session_id);
CREATE INDEX idx_messages_sender_id ON messages(sender_id);
CREATE INDEX idx_messages_recipient_id ON messages(recipient_id);
CREATE INDEX idx_messages_created_at ON messages(created_at);
CREATE INDEX idx_messages_message_type ON messages(message_type);
CREATE INDEX idx_messages_status ON messages(message_status);
CREATE INDEX idx_messages_session_created ON messages(session_id, created_at);

-- Session participants indexes
CREATE INDEX idx_session_participants_session ON session_participants(session_id);
CREATE INDEX idx_session_participants_user ON session_participants(user_id);
CREATE INDEX idx_session_participants_status ON session_participants(status);

-- System logs indexes
CREATE INDEX idx_system_logs_event_type ON system_logs(event_type);
CREATE INDEX idx_system_logs_component ON system_logs(component);
CREATE INDEX idx_system_logs_user_id ON system_logs(user_id);
CREATE INDEX idx_system_logs_created_at ON system_logs(created_at);
CREATE INDEX idx_system_logs_level ON system_logs(log_level);

-- Key rotation log indexes
CREATE INDEX idx_key_rotation_user_id ON key_rotation_log(user_id);
CREATE INDEX idx_key_rotation_status ON key_rotation_log(rotation_status);
CREATE INDEX idx_key_rotation_initiated ON key_rotation_log(initiated_at);

-- ================================================================================
-- VIEWS for Common Queries
-- ================================================================================

-- Active users with their current keys
CREATE VIEW active_users_with_keys AS
SELECT 
    u.user_id,
    u.username,
    u.email,
    u.display_name,
    u.account_status,
    u.created_at,
    u.last_login_at,
    uk.key_id,
    uk.algorithm,
    uk.key_status,
    uk.created_at as key_created_at
FROM users u
LEFT JOIN user_keys uk ON u.user_id = uk.user_id AND uk.key_status = 'active'
WHERE u.account_status = 'active';

-- Active chat sessions with participant information
CREATE VIEW active_chat_sessions AS
SELECT 
    cs.session_id,
    cs.session_status,
    cs.key_exchange_complete,
    cs.message_count,
    cs.created_at,
    cs.last_activity_at,
    u1.username as user1_username,
    u2.username as user2_username
FROM chat_sessions cs
JOIN users u1 ON cs.user1_id = u1.user_id
JOIN users u2 ON cs.user2_id = u2.user_id
WHERE cs.session_status = 'active';

-- Recent messages with sender information
CREATE VIEW recent_messages AS
SELECT 
    m.message_id,
    m.session_id,
    m.message_type,
    m.message_status,
    m.created_at,
    u.username as sender_username,
    cs.session_status
FROM messages m
JOIN users u ON m.sender_id = u.user_id
JOIN chat_sessions cs ON m.session_id = cs.session_id
WHERE m.message_status != 'deleted'
ORDER BY m.created_at DESC;

-- ================================================================================
-- TRIGGERS for Data Integrity and Automation
-- ================================================================================

-- Update updated_at timestamp for users
CREATE TRIGGER update_users_timestamp 
    AFTER UPDATE ON users
    BEGIN
        UPDATE users SET updated_at = datetime('now', 'utc') WHERE user_id = NEW.user_id;
    END;

-- Update last_activity_at for chat sessions when messages are added
CREATE TRIGGER update_session_activity
    AFTER INSERT ON messages
    BEGIN
        UPDATE chat_sessions 
        SET last_activity_at = datetime('now', 'utc'),
            message_count = message_count + 1
        WHERE session_id = NEW.session_id;
    END;

-- Log key rotation events
CREATE TRIGGER log_key_rotation
    AFTER UPDATE ON user_keys
    WHEN OLD.key_status = 'active' AND NEW.key_status != 'active'
    BEGIN
        INSERT INTO system_logs (log_level, event_type, component, user_id, message, details)
        VALUES (
            'INFO',
            'key_status_change',
            'ml-kem',
            NEW.user_id,
            'ML-KEM key status changed from ' || OLD.key_status || ' to ' || NEW.key_status,
            '{"key_id": ' || NEW.key_id || ', "algorithm": "' || NEW.algorithm || '"}'
        );
    END;

-- ================================================================================
-- SAMPLE DATA for Testing (Optional)
-- ================================================================================

-- Insert sample users (passwords are bcrypt hashed versions of simple passwords)
INSERT INTO users (username, email, password_hash, salt, email_verified, full_name, display_name) VALUES
('alice', 'alice@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4z8bGx8PUK', 'salt_alice_123', 1, 'Alice Johnson', 'Alice'),
('bob', 'bob@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4z8bGx8PUK', 'salt_bob_456', 1, 'Bob Smith', 'Bob'),
('charlie', 'charlie@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4z8bGx8PUK', 'salt_charlie_789', 1, 'Charlie Brown', 'Charlie'),
('demo', 'demo@example.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4z8bGx8PUK', 'salt_demo_000', 1, 'Demo User', 'Demo');

-- ================================================================================
-- PostgreSQL Migration Notes
-- ================================================================================

/*
When migrating to PostgreSQL, make these changes:

1. Data Types:
   - INTEGER PRIMARY KEY AUTOINCREMENT → SERIAL PRIMARY KEY or BIGSERIAL
   - TEXT → VARCHAR(n) or TEXT (both work in PostgreSQL)
   - BLOB → BYTEA
   - INTEGER (for booleans) → BOOLEAN
   - TEXT (for timestamps) → TIMESTAMP WITH TIME ZONE

2. Functions:
   - datetime('now', 'utc') → NOW() or CURRENT_TIMESTAMP
   - length() → CHAR_LENGTH() or LENGTH()

3. Features to add in PostgreSQL:
   - UUID type for session_id and message_id
   - JSONB type for preferences and settings
   - Full-text search capabilities
   - Advanced indexing (GIN, GIST)
   - Partitioning for large tables
   - Row-level security (RLS)

4. Example PostgreSQL-specific improvements:
   - CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
   - ALTER TABLE chat_sessions ALTER COLUMN session_id TYPE UUID USING session_id::UUID;
   - ALTER TABLE users ALTER COLUMN preferences TYPE JSONB USING preferences::JSONB;
   - CREATE INDEX CONCURRENTLY idx_messages_content_gin ON messages USING GIN(to_tsvector('english', content));
*/
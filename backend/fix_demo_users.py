#!/usr/bin/env python3
"""
Fix Demo Users - Handle existing users gracefully
"""

import sqlite3
import bcrypt
import secrets

def fix_demo_users():
    """Fix demo users by updating existing ones or creating missing ones."""
    
    db_path = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v3\backend\database\ml_kem_app.db"
    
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
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("🔍 Checking existing users...")
        
        # First, check what users exist
        cursor.execute("SELECT username, email FROM users")
        existing_users = cursor.fetchall()
        
        print(f"📊 Found {len(existing_users)} existing users:")
        for username, email in existing_users:
            print(f"   - {username} ({email})")
        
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
                        SET password_hash = ?, salt = ?, updated_at = datetime('now', 'utc')
                        WHERE username = ?
                    """, (password_hash, salt, username))
                    print(f"🔄 Updated password for existing user: {username}")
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
        
        print(f"\n📊 Summary:")
        print(f"   ✅ Created: {created_count} users")
        print(f"   🔄 Updated: {updated_count} users") 
        print(f"   ⚠️  Skipped: {skipped_count} users")
        
        # Now create ML-KEM keys for users who don't have them
        print(f"\n🔑 Checking ML-KEM keys...")
        
        cursor.execute("SELECT user_id, username FROM users")
        all_users = cursor.fetchall()
        
        keys_created = 0
        for user_id, username in all_users:
            # Check if user has active keys
            cursor.execute("SELECT key_id FROM user_keys WHERE user_id = ? AND key_status = 'active'", (user_id,))
            existing_key = cursor.fetchone()
            
            if not existing_key:
                # Create mock ML-KEM keys (in real implementation, use actual ML-KEM)
                public_key = secrets.token_bytes(1184)   # ML-KEM-768 public key size
                private_key = secrets.token_bytes(2400)  # ML-KEM-768 private key size
                
                cursor.execute("""
                    INSERT INTO user_keys (
                        user_id, public_key, private_key, algorithm,
                        key_size, security_level, key_status
                    ) VALUES (?, ?, ?, 'ML-KEM-768', 768, 'NIST-3', 'active')
                """, (user_id, public_key, private_key))
                
                print(f"🔑 Created ML-KEM keys for: {username}")
                keys_created += 1
            else:
                print(f"✅ {username} already has ML-KEM keys")
        
        print(f"\n🔑 Created keys for {keys_created} users")
        
        conn.commit()
        conn.close()
        
        print(f"\n✅ Demo users setup completed!")
        return True
        
    except Exception as e:
        print(f"❌ Error fixing demo users: {e}")
        return False

def verify_setup():
    """Verify the complete database setup."""
    
    db_path = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v3\backend\database\ml_kem_app.db"
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print(f"\n🔍 Verifying database setup...")
        
        # Check users
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT username, email, user_role FROM users ORDER BY username")
        users = cursor.fetchall()
        
        print(f"👥 Users ({user_count}):")
        for username, email, role in users:
            print(f"   - {username} ({email}) [{role}]")
        
        # Check keys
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
                print(f"   - {username}: No keys")
        
        # Check demo credentials work
        print(f"\n🔐 Demo Credentials:")
        demo_creds = [
            ('alice', 'wonderland'),
            ('bob', 'builder123'), 
            ('charlie', 'chocolate456'),
            ('demo', 'demo123'),
            ('pqc_admin', 'quantum_safe_2024')
        ]
        
        for username, password in demo_creds:
            cursor.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
            result = cursor.fetchone()
            
            if result:
                stored_hash = result[0]
                # Verify password
                try:
                    if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                        print(f"   ✅ {username}:{password}")
                    else:
                        print(f"   ❌ {username}:{password} (password mismatch)")
                except:
                    print(f"   ⚠️  {username}:{password} (hash format issue)")
            else:
                print(f"   ❌ {username}:{password} (user not found)")
        
        conn.close()
        
        print(f"\n🎉 Database verification complete!")
        print(f"🚀 Your ML-KEM database is ready for use!")
        
        return True
        
    except Exception as e:
        print(f"❌ Verification error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 80)
    print("🔧 ML-KEM Demo Users Fix & Verification")
    print("=" * 80)
    
    # Fix demo users
    if fix_demo_users():
        # Verify setup
        verify_setup()
    else:
        print("❌ Failed to fix demo users")
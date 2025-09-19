#!/usr/bin/env python3
"""
Reset Chat Database Script
Clears all chat sessions and messages to start fresh with fixed chat.py
"""

import os
import sqlite3
import json
from datetime import datetime

def reset_chat_database():
    """Reset chat database by deleting all chat-related data"""
    
    # Database path - update this to match your setup
    db_path = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v3\backend\database\ml_kem_app.db"
    
    if not os.path.exists(db_path):
        print(f"❌ Database not found: {db_path}")
        print("Please update the db_path variable in this script")
        return False
    
    try:
        print("=" * 60)
        print("🗑️  RESETTING CHAT DATABASE")
        print("=" * 60)
        
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get current counts before deletion
        print("📊 Current database state:")
        
        cursor.execute("SELECT COUNT(*) FROM chat_sessions")
        sessions_count = cursor.fetchone()[0]
        print(f"   Chat Sessions: {sessions_count}")
        
        cursor.execute("SELECT COUNT(*) FROM messages")
        messages_count = cursor.fetchone()[0]
        print(f"   Messages: {messages_count}")
        
        # Check if session_participants table exists
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='session_participants'")
        has_participants_table = cursor.fetchone() is not None
        
        participants_count = 0
        if has_participants_table:
            cursor.execute("SELECT COUNT(*) FROM session_participants")
            participants_count = cursor.fetchone()[0]
            print(f"   Session Participants: {participants_count}")
        
        cursor.execute("SELECT COUNT(*) FROM users")
        users_count = cursor.fetchone()[0]
        print(f"   Users: {users_count} (will be preserved)")
        
        cursor.execute("SELECT COUNT(*) FROM user_keys")
        keys_count = cursor.fetchone()[0]
        print(f"   User Keys: {keys_count} (will be preserved)")
        
        if sessions_count == 0 and messages_count == 0 and participants_count == 0:
            print("\n✅ Database is already clean - no chat data to delete")
            conn.close()
            return True
        
        print(f"\n⚠️  About to delete:")
        print(f"   - {sessions_count} chat sessions")
        print(f"   - {messages_count} messages")
        if has_participants_table:
            print(f"   - {participants_count} session participants")
        print(f"   - User accounts and keys will be PRESERVED")
        
        # Confirm deletion
        confirm = input(f"\n❓ Proceed with deletion? (type 'YES' to confirm): ")
        if confirm != 'YES':
            print("❌ Deletion cancelled")
            conn.close()
            return False
        
        print(f"\n🗑️  Starting deletion...")
        
        # Disable foreign key constraints temporarily
        cursor.execute("PRAGMA foreign_keys = OFF")
        
        # Delete all messages first (due to foreign key constraints)
        print("   Deleting messages...")
        cursor.execute("DELETE FROM messages")
        deleted_messages = cursor.rowcount
        print(f"   ✅ Deleted {deleted_messages} messages")
        
        # Delete session participants if table exists
        if has_participants_table:
            print("   Deleting session participants...")
            cursor.execute("DELETE FROM session_participants")
            deleted_participants = cursor.rowcount
            print(f"   ✅ Deleted {deleted_participants} session participants")
        
        # Delete all chat sessions
        print("   Deleting chat sessions...")
        cursor.execute("DELETE FROM chat_sessions")
        deleted_sessions = cursor.rowcount
        print(f"   ✅ Deleted {deleted_sessions} chat sessions")
        
        # Re-enable foreign key constraints
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Reset auto-increment counters (if any)
        cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('chat_sessions', 'messages', 'session_participants')")
        
        # Log the reset event in system_logs
        try:
            cursor.execute("""
                INSERT INTO system_logs (
                    log_level, event_type, component, message, details
                ) VALUES (
                    'INFO', 'database_reset', 'chat',
                    'Chat database reset - all sessions and messages deleted',
                    ?
                )
            """, (json.dumps({
                "deleted_sessions": deleted_sessions,
                "deleted_messages": deleted_messages,
                "deleted_participants": deleted_participants if has_participants_table else 0,
                "reset_timestamp": datetime.now().isoformat(),
                "reason": "fresh_start_with_fixed_encryption"
            }),))
            print(f"   ✅ Logged reset event")
        except Exception as e:
            print(f"   ⚠️  Could not log reset event: {e}")
        
        # Commit all changes
        conn.commit()
        
        # Verify deletion
        print(f"\n🔍 Verifying deletion...")
        cursor.execute("SELECT COUNT(*) FROM chat_sessions")
        remaining_sessions = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM messages")
        remaining_messages = cursor.fetchone()[0]
        
        if remaining_sessions == 0 and remaining_messages == 0:
            print(f"   ✅ Verification successful - all chat data deleted")
        else:
            print(f"   ❌ Verification failed - some data remains")
            print(f"      Remaining sessions: {remaining_sessions}")
            print(f"      Remaining messages: {remaining_messages}")
        
        conn.close()
        
        print(f"\n🎉 CHAT DATABASE RESET COMPLETE!")
        print(f"=" * 60)
        print(f"📊 Summary:")
        print(f"   ✅ Deleted {deleted_sessions} chat sessions")
        print(f"   ✅ Deleted {deleted_messages} messages")
        if has_participants_table:
            print(f"   ✅ Deleted {deleted_participants} session participants")
        print(f"   ✅ Preserved {users_count} user accounts")
        print(f"   ✅ Preserved {keys_count} ML-KEM keypairs")
        print(f"   ✅ Database ready for fresh chat sessions")
        print(f"=" * 60)
        
        return True
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

def show_browser_cleanup_instructions():
    """Show instructions for cleaning browser localStorage"""
    print(f"\n🌐 BROWSER CLEANUP INSTRUCTIONS")
    print(f"=" * 60)
    print(f"To complete the reset, also clear browser localStorage:")
    print(f"")
    print(f"1. Open your browser's Developer Tools (F12)")
    print(f"2. Go to the Console tab")
    print(f"3. Paste and run this JavaScript code:")
    print(f"")
    print(f"   // Clear all chat-related localStorage")
    print(f"   Object.keys(localStorage).forEach(key => {{")
    print(f"       if (key.startsWith('chat_key_')) {{")
    print(f"           localStorage.removeItem(key);")
    print(f"           console.log('Removed:', key);")
    print(f"       }}")
    print(f"   }});")
    print(f"   console.log('✅ All chat keys cleared from localStorage');")
    print(f"")
    print(f"4. Refresh the page")
    print(f"")
    print(f"This will clear all stored session keys from the browser.")
    print(f"=" * 60)

def main():
    """Main function"""
    print(f"🔄 ML-KEM Chat Database Reset Tool")
    print(f"This script will delete ALL chat sessions and messages")
    print(f"User accounts and ML-KEM keys will be preserved")
    print(f"")
    
    # Perform database reset
    success = reset_chat_database()
    
    if success:
        # Show browser cleanup instructions
        show_browser_cleanup_instructions()
        
        print(f"\n✅ NEXT STEPS:")
        print(f"1. Clear browser localStorage (see instructions above)")
        print(f"2. Restart your chat server (chat.py)")
        print(f"3. Refresh your browser")
        print(f"4. Start new chat sessions")
        print(f"")
        print(f"🎯 The fixed chat.py will now work properly:")
        print(f"   - Alice performs encapsulation → stores 1088-byte ciphertext")
        print(f"   - Charlie performs decapsulation → gets shared secret")
        print(f"   - Both can encrypt/decrypt messages")
        print(f"")
        print(f"🔒 All new chats will use proper end-to-end encryption!")
        
    else:
        print(f"\n❌ Reset failed. Please check the error messages above.")

if __name__ == "__main__":
    main()
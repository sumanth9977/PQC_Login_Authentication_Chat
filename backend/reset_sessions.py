#!/usr/bin/env python3
"""
Reset Incomplete Chat Sessions Script
Resets key_exchange_complete flag for sessions where frontend lacks stored keys
This allows proper re-key exchange for existing sessions
"""

import os
import sys
from datetime import datetime

# Import the database infrastructure
try:
    from db_config import create_database_manager, create_dao_instances
    DB_CONFIG_AVAILABLE = True
except ImportError:
    print("❌ ERROR: Cannot import db_config.py")
    sys.exit(1)

# Database path
DB_PATH = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v4\backend\database\ml_kem_app.db"

def reset_incomplete_sessions():
    """Reset sessions that are marked complete but frontend has no keys"""
    
    print("=" * 80)
    print("🔄 CHAT SESSION RESET SCRIPT")
    print("=" * 80)
    print("🎯 Reset sessions marked complete but missing frontend keys")
    print()
    
    try:
        # Connect to database
        db_manager = create_database_manager(db_path=DB_PATH)
        user_dao, keys_dao, sessions_dao, messages_dao, logs_dao = create_dao_instances(db_manager)
        
        print("🔌 Connected to database successfully")
        
        # Get all sessions marked as complete
        complete_sessions_query = """
            SELECT cs.session_id, cs.user1_id, cs.user2_id, 
                   u1.username as user1_name, u2.username as user2_name,
                   cs.key_exchange_complete, cs.created_at,
                   COUNT(m.message_id) as message_count
            FROM chat_sessions cs
            JOIN users u1 ON cs.user1_id = u1.user_id
            JOIN users u2 ON cs.user2_id = u2.user_id
            LEFT JOIN messages m ON cs.session_id = m.session_id
            WHERE cs.key_exchange_complete = 1
            GROUP BY cs.session_id
            ORDER BY cs.created_at DESC
        """
        
        sessions = db_manager.execute_query(complete_sessions_query)
        
        print(f"📊 Found {len(sessions)} sessions marked as complete:")
        if sessions:
            for session in sessions:
                print(f"   • {session['user1_name']} ↔ {session['user2_name']}")
                print(f"     Session: {session['session_id'][:8]}...")
                print(f"     Messages: {session['message_count']}")
                print(f"     Created: {session['created_at']}")
                print()
        
        if not sessions:
            print("✅ No sessions to reset!")
            return
        
        print("⚠️  This will reset key_exchange_complete flag to allow re-key exchange")
        print("   • Sessions will be marked as 'initializing'")
        print("   • Frontend can perform fresh key exchange")
        print("   • Messages will remain encrypted until new keys are established")
        print()
        
        confirm = input("Reset all complete sessions? (type 'YES' to confirm): ")
        if confirm != 'YES':
            print("❌ Reset cancelled")
            return
        
        # Reset sessions
        print("\n🔄 Resetting sessions...")
        
        reset_count = 0
        with db_manager.get_transaction() as conn:
            for session in sessions:
                # Reset the session
                update_query = """
                    UPDATE chat_sessions 
                    SET key_exchange_complete = 0,
                        session_status = 'initializing',
                        shared_secret = NULL,
                        key_exchange_completed_at = NULL
                    WHERE session_id = ?
                """
                
                result = db_manager.execute_update(update_query, (session['session_id'],))
                if result > 0:
                    print(f"   ✅ Reset session: {session['user1_name']} ↔ {session['user2_name']}")
                    reset_count += 1
                
                # Log the reset
                logs_dao.log_event(
                    "INFO", "session_reset", "maintenance",
                    f"Reset session {session['session_id']} for re-key exchange",
                    details={
                        "session_id": session['session_id'],
                        "participants": [session['user1_name'], session['user2_name']],
                        "reason": "frontend_missing_keys",
                        "message_count": session['message_count']
                    }
                )
        
        print(f"\n✅ Reset {reset_count} sessions successfully!")
        
        # Verify reset
        remaining_complete = db_manager.execute_single("SELECT COUNT(*) as count FROM chat_sessions WHERE key_exchange_complete = 1")['count']
        initializing = db_manager.execute_single("SELECT COUNT(*) as count FROM chat_sessions WHERE key_exchange_complete = 0")['count']
        
        print(f"\n📊 Post-Reset Status:")
        print(f"   🔄 Initializing Sessions: {initializing}")
        print(f"   ✅ Complete Sessions: {remaining_complete}")
        
        print("\n🚀 Next Steps:")
        print("   1. Refresh your frontend application")
        print("   2. Start chat with same user again")
        print("   3. Frontend will perform fresh key exchange")
        print("   4. New shared secret will be stored in localStorage")
        print("   5. Messages will be decryptable with new keys")
        
        print("\n⚠️  Note: Previous messages encrypted with old keys may not be decryptable")
        print("   This is expected behavior for true E2E encryption")
        
    except Exception as e:
        print(f"❌ Reset failed: {e}")
        return

def main():
    print("🔐 ML-KEM Session Reset Tool")
    print("   Fix sessions marked complete but missing frontend keys")
    print()
    
    reset_incomplete_sessions()
    
    print("\n" + "=" * 80)
    print("🎉 SESSION RESET COMPLETED!")
    print("=" * 80)
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Enhanced Chat Database Cleanup Script
Uses the existing DatabaseManager and DAO infrastructure from db_config.py
Removes all existing chat sessions and messages to allow fresh start with E2E encryption
"""

import os
import sys
from datetime import datetime
from pathlib import Path

# Import the database infrastructure
try:
    from db_config import create_database_manager, create_dao_instances
    DB_CONFIG_AVAILABLE = True
except ImportError:
    print("❌ ERROR: Cannot import db_config.py")
    print("   Make sure db_config.py is in the same directory as this script")
    sys.exit(1)

# Database path (user's specific path)
DB_PATH = r"C:\Users\DELL\OneDrive\Quantum_Projects\Quantum_React_Project_v4\backend\database\ml_kem_app.db"

class ChatDatabaseCleaner:
    """Enhanced chat database cleaner using the existing DAO infrastructure"""
    
    def __init__(self):
        """Initialize the cleaner with database manager and DAOs"""
        self.db_path = DB_PATH
        self.db_manager = None
        self.user_dao = None
        self.keys_dao = None
        self.sessions_dao = None
        self.messages_dao = None
        self.logs_dao = None
    
    def connect_to_database(self):
        """Connect to database using the existing infrastructure"""
        try:
            # Check if database exists
            if not os.path.exists(self.db_path):
                print(f"❌ ERROR: Database not found at {self.db_path}")
                return False
            
            # Create database manager with the correct path
            self.db_manager = create_database_manager(db_path=self.db_path)
            
            # Create DAO instances
            self.user_dao, self.keys_dao, self.sessions_dao, self.messages_dao, self.logs_dao = create_dao_instances(self.db_manager)
            
            print("🔌 Connected to database successfully using DatabaseManager")
            return True
            
        except Exception as e:
            print(f"❌ Failed to connect to database: {e}")
            return False
    
    def get_current_stats(self):
        """Get current database statistics"""
        try:
            # Get users count
            users = self.user_dao.get_all_users()
            user_count = len(users)
            
            # Get chat sessions count using direct query
            sessions_query = "SELECT COUNT(*) as count FROM chat_sessions"
            sessions_result = self.db_manager.execute_single(sessions_query)
            session_count = sessions_result['count'] if sessions_result else 0
            
            # Get messages count using direct query
            messages_query = "SELECT COUNT(*) as count FROM messages"
            messages_result = self.db_manager.execute_single(messages_query)
            message_count = messages_result['count'] if messages_result else 0
            
            # Get session details
            sessions_details_query = """
                SELECT cs.session_id, u1.username as user1, u2.username as user2,
                       cs.key_exchange_complete, cs.created_at
                FROM chat_sessions cs
                JOIN users u1 ON cs.user1_id = u1.user_id
                JOIN users u2 ON cs.user2_id = u2.user_id
                ORDER BY cs.created_at DESC
            """
            sessions_details = self.db_manager.execute_query(sessions_details_query)
            
            return {
                'user_count': user_count,
                'session_count': session_count,
                'message_count': message_count,
                'users': users,
                'sessions_details': sessions_details
            }
            
        except Exception as e:
            print(f"❌ Failed to get database statistics: {e}")
            return None
    
    def display_current_state(self, stats):
        """Display current database state"""
        print(f"📊 Current Database State:")
        print(f"   👥 Users: {stats['user_count']}")
        print(f"   💬 Chat Sessions: {stats['session_count']}")
        print(f"   📨 Messages: {stats['message_count']}")
        
        if stats['session_count'] > 0:
            print(f"\n📋 Existing Chat Sessions:")
            for session in stats['sessions_details']:
                status = "✅ Complete" if session['key_exchange_complete'] else "⏳ Incomplete"
                print(f"   • {session['user1']} ↔ {session['user2']} ({status})")
                print(f"     Session ID: {session['session_id'][:8]}...")
                print(f"     Created: {session['created_at']}")
        
        if stats['user_count'] > 0:
            print(f"\n👥 Existing Users:")
            for user in stats['users']:
                role_indicator = "👑" if user['user_role'] == 'admin' else "👤"
                print(f"   {role_indicator} {user['username']} ({user['email']})")
    
    def cleanup_chat_data(self):
        """Clean up all chat-related data using DAO methods and transactions"""
        try:
            print("🧹 Starting chat data cleanup...")
            
            # Use transaction for atomic cleanup
            with self.db_manager.get_transaction() as conn:
                cursor = conn.cursor()
                
                print("🗑️  Step 1: Deleting all messages...")
                # Delete messages first (foreign key constraint)
                messages_deleted = self.db_manager.execute_update("DELETE FROM messages")
                print(f"   ✅ Deleted {messages_deleted} messages")
                
                print("🗑️  Step 2: Deleting all session participants...")
                # Delete session participants
                participants_deleted = self.db_manager.execute_update("DELETE FROM session_participants")
                print(f"   ✅ Deleted {participants_deleted} session participant records")
                
                print("🗑️  Step 3: Deleting all chat sessions...")
                # Delete chat sessions
                sessions_deleted = self.db_manager.execute_update("DELETE FROM chat_sessions")
                print(f"   ✅ Deleted {sessions_deleted} chat sessions")
                
                print("🔄 Step 4: Resetting sequence counters...")
                # Reset auto-increment counters
                cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('chat_sessions', 'messages', 'session_participants')")
                print("   ✅ Reset sequence counters")
                
                print("📝 Step 5: Logging cleanup event...")
                # Log the cleanup event using the logs DAO
                self.logs_dao.log_event(
                    "INFO", "chat_data_cleanup", "maintenance",
                    f"Chat database cleanup completed - removed {sessions_deleted} sessions and {messages_deleted} messages",
                    details={
                        "cleanup_type": "full_chat_reset",
                        "sessions_deleted": sessions_deleted,
                        "messages_deleted": messages_deleted,
                        "participants_deleted": participants_deleted,
                        "reason": "preparation_for_e2e_encryption"
                    }
                )
                print("   ✅ Logged cleanup event")
            
            return {
                'messages_deleted': messages_deleted,
                'sessions_deleted': sessions_deleted,
                'participants_deleted': participants_deleted
            }
            
        except Exception as e:
            print(f"❌ Cleanup failed: {e}")
            raise
    
    def verify_cleanup(self):
        """Verify that cleanup was successful"""
        try:
            print("🔍 Verifying cleanup...")
            
            # Check remaining data
            remaining_sessions = self.db_manager.execute_single("SELECT COUNT(*) as count FROM chat_sessions")['count']
            remaining_messages = self.db_manager.execute_single("SELECT COUNT(*) as count FROM messages")['count']
            remaining_participants = self.db_manager.execute_single("SELECT COUNT(*) as count FROM session_participants")['count']
            
            # Check that users and keys are preserved
            users_count = len(self.user_dao.get_all_users())
            keys_query = "SELECT COUNT(*) as count FROM user_keys WHERE key_status = 'active'"
            keys_count = self.db_manager.execute_single(keys_query)['count']
            
            print(f"📊 Post-Cleanup Verification:")
            print(f"   💬 Remaining Sessions: {remaining_sessions}")
            print(f"   📨 Remaining Messages: {remaining_messages}")
            print(f"   👥 Remaining Participants: {remaining_participants}")
            print(f"   👤 Preserved Users: {users_count}")
            print(f"   🔑 Preserved Keys: {keys_count}")
            
            # Verify cleanup success
            cleanup_successful = (
                remaining_sessions == 0 and 
                remaining_messages == 0 and 
                remaining_participants == 0 and
                users_count > 0 and 
                keys_count > 0
            )
            
            if cleanup_successful:
                print("✅ Cleanup verification PASSED!")
                print("   All chat data removed, users and keys preserved")
                return True
            else:
                print("❌ Cleanup verification FAILED!")
                print("   Some data may not have been properly cleaned")
                return False
                
        except Exception as e:
            print(f"❌ Verification failed: {e}")
            return False
    
    def cleanup_frontend_storage(self):
        """Provide instructions for frontend storage cleanup"""
        print("\n🌐 Frontend Storage Cleanup Instructions:")
        print("   The following browser localStorage keys should be cleared:")
        print("   • All keys starting with 'chat_key_'")
        print("   • sessionSharedSecrets state")
        print("\n   JavaScript command to run in browser console:")
        print("   ```javascript")
        print("   // Clear all chat session keys")
        print("   Object.keys(localStorage).forEach(key => {")
        print("       if (key.startsWith('chat_key_')) {")
        print("           localStorage.removeItem(key);")
        print("       }")
        print("   });")
        print("   console.log('Frontend chat keys cleared');")
        print("   ```")
        print("\n   Or simply refresh the page after starting new chats.")

def main():
    """Main cleanup function"""
    print("=" * 80)
    print("🔐 ML-KEM CHAT DATABASE CLEANUP - ENHANCED VERSION")
    print("=" * 80)
    print("🎯 Preparing for True End-to-End Encryption")
    print("💡 Uses existing DatabaseManager and DAO infrastructure")
    print()
    
    # Initialize cleaner
    cleaner = ChatDatabaseCleaner()
    
    # Connect to database
    print(f"📍 Database: {cleaner.db_path}")
    if not cleaner.connect_to_database():
        return
    
    # Get current state
    print("\n📊 Analyzing current database state...")
    stats = cleaner.get_current_stats()
    if stats is None:
        return
    
    cleaner.display_current_state(stats)
    
    # Check if cleanup is needed
    if stats['session_count'] == 0 and stats['message_count'] == 0:
        print("\n✅ No chat data to clean up!")
        print("   Your database is already ready for E2E encryption.")
        return
    
    # Confirm cleanup
    print(f"\n⚠️  WARNING: This will permanently delete ALL chat data!")
    print(f"   📊 Will delete: {stats['session_count']} sessions, {stats['message_count']} messages")
    print(f"   ✅ Will preserve: {stats['user_count']} users and their ML-KEM keys")
    print(f"   🎯 Purpose: Enable proper E2E encryption with localStorage key storage")
    print()
    
    confirm = input("Do you want to proceed with cleanup? (type 'YES' to confirm): ")
    if confirm != 'YES':
        print("❌ Cleanup cancelled by user")
        return
    
    # Perform cleanup
    print("\n🧹 Performing cleanup...")
    try:
        cleanup_results = cleaner.cleanup_chat_data()
        print(f"\n✅ Cleanup completed successfully!")
        print(f"   🗑️  Deleted {cleanup_results['sessions_deleted']} sessions")
        print(f"   🗑️  Deleted {cleanup_results['messages_deleted']} messages") 
        print(f"   🗑️  Deleted {cleanup_results['participants_deleted']} participant records")
        
    except Exception as e:
        print(f"\n❌ Cleanup failed: {e}")
        return
    
    # Verify cleanup
    print()
    if not cleaner.verify_cleanup():
        return
    
    # Frontend cleanup instructions
    cleaner.cleanup_frontend_storage()
    
    # Final success message
    print("\n" + "=" * 80)
    print("🎉 CHAT DATABASE CLEANUP COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    print("✅ All existing chat sessions and messages removed")
    print("✅ User accounts and ML-KEM keys preserved")
    print("✅ Database ready for TRUE end-to-end encryption")
    print("\n🚀 Next Steps:")
    print("   1. Restart your chat server (chat.py)")
    print("   2. Refresh your frontend application")
    print("   3. Clear browser localStorage (optional - see instructions above)")
    print("   4. Start new chats - they will use proper E2E encryption")
    print("   5. Shared secrets will be stored in localStorage for future sessions")
    print("\n💡 New chat sessions will now:")
    print("   • Perform proper ML-KEM key exchange")
    print("   • Store shared secrets in frontend localStorage")
    print("   • Enable true end-to-end encryption")
    print("   • Allow message decryption on session reconnection")
    print("=" * 80)
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    main()
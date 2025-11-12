"""
SQLite database manager for handling conversations and messages.
"""
import sqlite3
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
import logging

from .models import Conversation, Message


class DatabaseManager:
    """Manages SQLite database operations for conversations and messages."""
    
    def __init__(self, db_path: str = "conversations.db"):
        """
        Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        self._init_database()
    
    def _get_connection(self):
        """Get a database connection with foreign keys enabled."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    
    def _init_database(self):
        """Initialize database and create tables if they don't exist."""
        try:
            with self._get_connection() as conn:
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS conversations (
                        conversation_id TEXT PRIMARY KEY,
                        preferences TEXT,  -- JSON string array
                        image_url TEXT,
                        finished INTEGER DEFAULT 0,  -- Boolean stored as INTEGER
                        language TEXT DEFAULT 'english',
                        language_confidence REAL DEFAULT 0.5,
                        created_at TEXT,
                        updated_at TEXT
                    )
                """)
                
                try:
                    conn.execute("""
                        ALTER TABLE conversations 
                        ADD COLUMN finished INTEGER DEFAULT 0
                    """)
                    self.logger.info("Added finished column to existing conversations table")
                except sqlite3.OperationalError:
                    pass
                
                try:
                    conn.execute("""
                        ALTER TABLE messages 
                        ADD COLUMN image_url TEXT
                    """)
                    self.logger.info("Added image_url column to existing messages table")
                except sqlite3.OperationalError:
                    pass
                
                try:
                    conn.execute("""
                        ALTER TABLE conversations 
                        ADD COLUMN language TEXT DEFAULT 'english'
                    """)
                    self.logger.info("Added language column to existing conversations table")
                except sqlite3.OperationalError:
                    pass
                
                try:
                    conn.execute("""
                        ALTER TABLE conversations 
                        ADD COLUMN language_confidence REAL DEFAULT 0.5
                    """)
                    self.logger.info("Added language_confidence column to existing conversations table")
                except sqlite3.OperationalError:
                    pass
                
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        message_id TEXT PRIMARY KEY,
                        conversation_id TEXT,
                        sender TEXT NOT NULL,
                        message TEXT NOT NULL,
                        image_url TEXT,
                        created_at TEXT,
                        FOREIGN KEY (conversation_id) REFERENCES conversations (conversation_id)
                            ON DELETE CASCADE
                    )
                """)
                
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_messages_conversation_id 
                    ON messages(conversation_id)
                """)
                
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_messages_created_at 
                    ON messages(created_at)
                """)
                
                conn.commit()
                self.logger.info("Database initialized at %s", self.db_path)
                
        except sqlite3.Error as e:
            self.logger.error("Error initializing database: %s", e)
            raise
    
    def create_conversation(
        self, 
        preferences: List[str], 
        image_url: Optional[str] = None,
        finished: bool = False,
        conversation_id: Optional[str] = None,
        language: str = "english",
        language_confidence: float = 0.5
    ) -> Conversation:
        """
        Create a new conversation.
        
        Args:
            preferences: List of user preferences
            image_url: Optional URL to associated image
            finished: Whether the conversation is finished (default False)
            conversation_id: Optional custom conversation ID (generates UUID if not provided)
            language: Language of the conversation (default "english")
            language_confidence: Confidence score for language detection (default 0.5)
            
        Returns:
            Created Conversation object
        """
        if conversation_id is None:
            conversation_id = str(uuid.uuid4())
            
        now = datetime.now()
        conversation = Conversation(
            conversation_id=conversation_id,
            preferences=preferences,
            image_url=image_url,
            finished=finished,
            language=language,
            language_confidence=language_confidence,
            created_at=now,
            updated_at=now
        )
        
        try:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO conversations 
                    (conversation_id, preferences, image_url, finished, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    conversation.conversation_id,
                    conversation.to_dict()['preferences'],
                    conversation.image_url,
                    int(conversation.finished),
                    conversation.created_at.isoformat(),
                    conversation.updated_at.isoformat()
                ))
                conn.commit()
                
            self.logger.info("Created conversation %s", conversation_id)
            return conversation
            
        except sqlite3.Error as e:
            self.logger.error("Error creating conversation: %s", e)
            raise
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """
        Get conversation by ID.
        
        Args:
            conversation_id: ID of conversation to retrieve
            
        Returns:
            Conversation object if found, None otherwise
        """
        try:
            with self._get_connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT * FROM conversations WHERE conversation_id = ?
                """, (conversation_id,))
                
                row = cursor.fetchone()
                if row:
                    return Conversation.from_dict(dict(row))
                return None
                
        except sqlite3.Error as e:
            self.logger.error("Error getting conversation %s: %s", conversation_id, e)
            raise
    
    def update_conversation(
        self, 
        conversation_id: str, 
        preferences: Optional[List[str]] = None,
        image_url: Optional[str] = None,
        finished: Optional[bool] = None,
        language: Optional[str] = None,
        language_confidence: Optional[float] = None
    ) -> Optional[Conversation]:
        """
        Update an existing conversation.
        
        Args:
            conversation_id: ID of conversation to update
            preferences: New preferences list
            image_url: New image URL
            finished: Whether conversation is finished
            language: Language of the conversation
            language_confidence: Confidence score for language detection
            
        Returns:
            Updated Conversation object if found, None otherwise
        """
        try:

            existing = self.get_conversation(conversation_id)
            if not existing:
                return None
            
            updates = []
            params = []
            
            if preferences is not None:
                import json
                updates.append("preferences = ?")
                params.append(json.dumps(preferences))
                
            if image_url is not None:
                updates.append("image_url = ?")
                params.append(image_url)
                
            if finished is not None:
                updates.append("finished = ?")
                params.append(int(finished))
                
            if language is not None:
                updates.append("language = ?")
                params.append(language)
                
            if language_confidence is not None:
                updates.append("language_confidence = ?")
                params.append(language_confidence)
                
            if not updates:
                return existing
            updates.append("updated_at = ?")
            params.append(datetime.now().isoformat())
            params.append(conversation_id)
            
            with self._get_connection() as conn:
                conn.execute(f"""
                    UPDATE conversations 
                    SET {', '.join(updates)}
                    WHERE conversation_id = ?
                """, params)
                conn.commit()
                
            return self.get_conversation(conversation_id)
            
        except sqlite3.Error as e:
            self.logger.error("Error updating conversation %s: %s", conversation_id, e)
            raise
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """
        Delete a conversation and all its messages.
        
        Args:
            conversation_id: ID of conversation to delete
            
        Returns:
            True if deleted, False if not found
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    DELETE FROM conversations WHERE conversation_id = ?
                """, (conversation_id,))
                
                conn.commit()
                deleted = cursor.rowcount > 0
                
                if deleted:
                    self.logger.info("Deleted conversation %s", conversation_id)
                    
                return deleted
                
        except sqlite3.Error as e:
            self.logger.error("Error deleting conversation %s: %s", conversation_id, e)
            raise
    
    def list_conversations(self, limit: Optional[int] = None) -> List[Conversation]:
        """
        List all conversations.
        
        Args:
            limit: Optional limit on number of conversations to return
            
        Returns:
            List of Conversation objects
        """
        try:
            with self._get_connection() as conn:
                conn.row_factory = sqlite3.Row
                
                query = "SELECT * FROM conversations ORDER BY created_at DESC"
                if limit:
                    query += f" LIMIT {limit}"
                    
                cursor = conn.execute(query)
                rows = cursor.fetchall()
                
                return [Conversation.from_dict(dict(row)) for row in rows]
                
        except sqlite3.Error as e:
            self.logger.error("Error listing conversations: %s", e)
            raise
    
    def list_conversations_by_status(self, finished: bool, limit: Optional[int] = None) -> List[Conversation]:
        """
        List conversations filtered by finished status.
        
        Args:
            finished: Whether to get finished or unfinished conversations
            limit: Optional limit on number of conversations to return
            
        Returns:
            List of Conversation objects
        """
        try:
            with self._get_connection() as conn:
                conn.row_factory = sqlite3.Row
                
                query = "SELECT * FROM conversations WHERE finished = ? ORDER BY created_at DESC"
                params = [int(finished)]
                
                if limit:
                    query += " LIMIT ?"
                    params.append(limit)
                    
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()
                
                return [Conversation.from_dict(dict(row)) for row in rows]
                
        except sqlite3.Error as e:
            self.logger.error("Error listing conversations by status: %s", e)
            raise
    
    def mark_conversation_finished(self, conversation_id: str) -> Optional[Conversation]:
        """
        Mark a conversation as finished.
        
        Args:
            conversation_id: ID of conversation to mark as finished
            
        Returns:
            Updated Conversation object if found, None otherwise
        """
        return self.update_conversation(conversation_id, finished=True)
    
    def mark_conversation_unfinished(self, conversation_id: str) -> Optional[Conversation]:
        """
        Mark a conversation as not finished.
        
        Args:
            conversation_id: ID of conversation to mark as unfinished
            
        Returns:
            Updated Conversation object if found, None otherwise
        """
        return self.update_conversation(conversation_id, finished=False)
    
    def add_message(
        self, 
        conversation_id: str, 
        sender: str, 
        message: str,
        message_id: Optional[str] = None,
        image_url: Optional[str] = None
    ) -> Message:
        """
        Add a message to a conversation.
        
        Args:
            conversation_id: ID of conversation
            sender: Message sender (e.g., 'user', 'assistant')
            message: Message content
            message_id: Optional custom message ID (generates UUID if not provided)
            
        Returns:
            Created Message object
        """
        if message_id is None:
            message_id = str(uuid.uuid4())
            
        msg = Message(
            message_id=message_id,
            conversation_id=conversation_id,
            sender=sender,
            message=message,
            image_url=image_url,
            created_at=datetime.now()
        )
        
        try:
            with self._get_connection() as conn:
                conn.execute("""
                    INSERT INTO messages 
                    (message_id, conversation_id, sender, message, image_url, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    msg.message_id,
                    msg.conversation_id,
                    msg.sender,
                    msg.message,
                    msg.image_url,
                    msg.created_at.isoformat()
                ))
                conn.commit()
                
            self.logger.info("Added message %s to conversation %s", message_id, conversation_id)
            return msg
            
        except sqlite3.Error as e:
            self.logger.error("Error adding message: %s", e)
            raise
    
    def update_message(
        self, 
        message_id: str, 
        image_url: Optional[str] = None,
        message: Optional[str] = None
    ) -> Optional[Message]:
        """
        Update a message with new content or image URL.
        
        Args:
            message_id: ID of message to update
            image_url: New image URL to set
            message: New message content (optional)
            
        Returns:
            Updated Message object if found, None otherwise
        """
        try:
            with self._get_connection() as conn:
                update_fields = []
                params = []
                
                if image_url is not None:
                    update_fields.append("image_url = ?")
                    params.append(image_url)
                
                if message is not None:
                    update_fields.append("message = ?")
                    params.append(message)
                
                if not update_fields:
                    self.logger.warning("No fields to update for message %s", message_id)
                    return None
                
                params.append(message_id)
                
                query = f"""
                    UPDATE messages 
                    SET {', '.join(update_fields)}
                    WHERE message_id = ?
                """
                
                cursor = conn.execute(query, params)
                
                if cursor.rowcount == 0:
                    self.logger.warning("Message %s not found for update", message_id)
                    return None
                
                conn.commit()
                
                return self.get_message_by_id(message_id)
                
        except sqlite3.Error as e:
            self.logger.error("Error updating message %s: %s", message_id, e)
            raise
    
    def get_message_by_id(self, message_id: str) -> Optional[Message]:
        """Get a single message by its ID."""
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT message_id, conversation_id, sender, message, image_url, created_at
                    FROM messages 
                    WHERE message_id = ?
                """, (message_id,))
                
                row = cursor.fetchone()
                if row:
                    return Message(
                        message_id=row[0],
                        conversation_id=row[1],
                        sender=row[2],
                        message=row[3],
                        image_url=row[4],
                        created_at=datetime.fromisoformat(row[5]) if row[5] else None
                    )
                return None
                
        except sqlite3.Error as e:
            self.logger.error("Error getting message %s: %s", message_id, e)
            raise
    
    def get_messages(
        self, 
        conversation_id: str, 
        limit: Optional[int] = None
    ) -> List[Message]:
        """
        Get messages for a conversation.
        
        Args:
            conversation_id: ID of conversation
            limit: Optional limit on number of messages to return
            
        Returns:
            List of Message objects ordered by creation time
        """
        try:
            with self._get_connection() as conn:
                conn.row_factory = sqlite3.Row
                
                query = """
                    SELECT * FROM messages 
                    WHERE conversation_id = ? 
                    ORDER BY created_at ASC
                """
                
                params = [conversation_id]
                if limit:
                    query += " LIMIT ?"
                    params.append(limit)
                    
                cursor = conn.execute(query, params)
                rows = cursor.fetchall()
                
                return [Message.from_dict(dict(row)) for row in rows]
                
        except sqlite3.Error as e:
            self.logger.error("Error getting messages for conversation %s: %s", conversation_id, e)
            raise
    
    def get_message(self, message_id: str) -> Optional[Message]:
        """
        Get a specific message by ID.
        
        Args:
            message_id: ID of message to retrieve
            
        Returns:
            Message object if found, None otherwise
        """
        try:
            with self._get_connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT * FROM messages WHERE message_id = ?
                """, (message_id,))
                
                row = cursor.fetchone()
                if row:
                    return Message.from_dict(dict(row))
                return None
                
        except sqlite3.Error as e:
            self.logger.error("Error getting message %s: %s", message_id, e)
            raise
    
    def delete_message(self, message_id: str) -> bool:
        """
        Delete a specific message.
        
        Args:
            message_id: ID of message to delete
            
        Returns:
            True if deleted, False if not found
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    DELETE FROM messages WHERE message_id = ?
                """, (message_id,))
                
                conn.commit()
                deleted = cursor.rowcount > 0
                
                if deleted:
                    self.logger.info("Deleted message %s", message_id)
                    
                return deleted
                
        except sqlite3.Error as e:
            self.logger.error("Error deleting message %s: %s", message_id, e)
            raise
    
    def get_conversation_stats(self, conversation_id: str) -> Dict[str, Any]:
        """
        Get statistics for a conversation.
        
        Args:
            conversation_id: ID of conversation
            
        Returns:
            Dictionary with conversation statistics
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as message_count,
                        MIN(created_at) as first_message,
                        MAX(created_at) as last_message
                    FROM messages 
                    WHERE conversation_id = ?
                """, (conversation_id,))
                
                row = cursor.fetchone()
                
                return {
                    'conversation_id': conversation_id,
                    'message_count': row[0],
                    'first_message': row[1],
                    'last_message': row[2]
                }
                
        except sqlite3.Error as e:
            self.logger.error("Error getting stats for conversation %s: %s", conversation_id, e)
            raise
    
    def delete_all_conversations(self) -> int:
        """
        Delete all conversations and messages from the database.
        
        Returns:
            Number of conversations deleted
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM conversations")
                count = cursor.fetchone()[0]
                

                conn.execute("DELETE FROM conversations")
                conn.commit()
                
                self.logger.info("Deleted all %d conversations and their messages", count)
                return count
                
        except sqlite3.Error as e:
            self.logger.error("Error deleting all conversations: %s", e)
            raise
    
    def delete_all_messages(self) -> int:
        """
        Delete all messages from the database (leaves conversations intact).
        
        Returns:
            Number of messages deleted
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM messages")
                count = cursor.fetchone()[0]

                conn.execute("DELETE FROM messages")
                conn.commit()
                
                self.logger.info("Deleted all %d messages", count)
                return count
                
        except sqlite3.Error as e:
            self.logger.error("Error deleting all messages: %s", e)
            raise
    
    def get_database_stats(self) -> Dict[str, Any]:
        """
        Get overall database statistics.
        
        Returns:
            Dictionary with database statistics
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.execute("SELECT COUNT(*) FROM conversations")
                total_conversations = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(*) FROM conversations WHERE finished = 1")
                finished_conversations = cursor.fetchone()[0]
                
                cursor = conn.execute("SELECT COUNT(*) FROM messages")
                total_messages = cursor.fetchone()[0]
                
                return {
                    'total_conversations': total_conversations,
                    'finished_conversations': finished_conversations,
                    'unfinished_conversations': total_conversations - finished_conversations,
                    'total_messages': total_messages
                }
                
        except sqlite3.Error as e:
            self.logger.error("Error getting database stats: %s", e)
            raise
    
    def close(self):
        """Close database connection (if needed for cleanup)."""

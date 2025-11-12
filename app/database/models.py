"""
SQLite database models for conversations and messages.
"""
import json
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from datetime import datetime


@dataclass
class Conversation:
    """Model for conversation data."""
    conversation_id: str
    preferences: List[str]
    image_url: Optional[str] = None
    finished: bool = False
    language: str = "english"
    language_confidence: float = 0.5
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert conversation to dictionary."""
        return {
            'conversation_id': self.conversation_id,
            'preferences': json.dumps(self.preferences),  # Store as JSON string
            'image_url': self.image_url,
            'finished': self.finished,
            'language': self.language,
            'language_confidence': self.language_confidence,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Conversation':
        """Create conversation from dictionary."""
        # Safely parse preferences with error handling
        preferences = []
        if data['preferences']:
            try:
                preferences = json.loads(data['preferences'])
                # Ensure it's a list
                if not isinstance(preferences, list):
                    preferences = []
            except (json.JSONDecodeError, TypeError):
                preferences = []
        
        created_at = datetime.fromisoformat(data['created_at']) if data['created_at'] else None
        updated_at = datetime.fromisoformat(data['updated_at']) if data['updated_at'] else None
        
        return cls(
            conversation_id=data['conversation_id'],
            preferences=preferences,
            image_url=data['image_url'],
            finished=bool(data.get('finished', False)),
            language=data.get('language', 'english'),
            language_confidence=float(data.get('language_confidence', 0.5)),
            created_at=created_at,
            updated_at=updated_at
        )


@dataclass 
class Message:
    """Model for message data."""
    message_id: str
    conversation_id: str
    sender: str
    message: str
    image_url: Optional[str] = None
    created_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            'message_id': self.message_id,
            'conversation_id': self.conversation_id,
            'sender': self.sender,
            'message': self.message,
            'image_url': self.image_url,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Message':
        """Create message from dictionary."""
        created_at = datetime.fromisoformat(data['created_at']) if data['created_at'] else None
        
        return cls(
            message_id=data['message_id'],
            conversation_id=data['conversation_id'],
            sender=data['sender'],
            message=data['message'],
            image_url=data['image_url'],
            created_at=created_at
        )

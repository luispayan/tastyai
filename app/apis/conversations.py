"""
Conversations CRUD API endpoints.
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional

from app.database.database_manager import DatabaseManager
from .models import (
    ConversationCreate, 
    ConversationUpdate, 
    ConversationResponse,
    MessageResponse
)

# Create router for conversations
router = APIRouter(prefix="/conversations", tags=["conversations"])

# Database manager instance
db_manager = DatabaseManager()


@router.post("", response_model=ConversationResponse)
async def create_conversation(conversation: ConversationCreate):
    """Create a new conversation."""
    try:
        created_conversation = db_manager.create_conversation(
            preferences=conversation.preferences,
            image_url=conversation.image_url,
            finished=conversation.finished,
            conversation_id=conversation.conversation_id
        )
        
        # Get message count for response
        stats = db_manager.get_conversation_stats(created_conversation.conversation_id)
        
        return ConversationResponse(
            conversation_id=created_conversation.conversation_id,
            preferences=created_conversation.preferences,
            image_url=created_conversation.image_url,
            finished=created_conversation.finished,
            created_at=created_conversation.created_at.isoformat() if created_conversation.created_at else None,
            updated_at=created_conversation.updated_at.isoformat() if created_conversation.updated_at else None,
            message_count=stats['message_count']
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating conversation: {str(e)}")


@router.get("", response_model=List[ConversationResponse])
async def list_conversations(
    limit: Optional[int] = None,
    finished: Optional[bool] = None
):
    """List all conversations with optional filtering."""
    try:
        if finished is not None:
            conversations = db_manager.list_conversations_by_status(finished=finished, limit=limit)
        else:
            conversations = db_manager.list_conversations(limit=limit)
        
        # Get message counts for each conversation
        response_conversations = []
        for conv in conversations:
            stats = db_manager.get_conversation_stats(conv.conversation_id)
            response_conversations.append(ConversationResponse(
                conversation_id=conv.conversation_id,
                preferences=conv.preferences,
                image_url=conv.image_url,
                finished=conv.finished,
                created_at=conv.created_at.isoformat() if conv.created_at else None,
                updated_at=conv.updated_at.isoformat() if conv.updated_at else None,
                message_count=stats['message_count']
            ))
        
        return response_conversations
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing conversations: {str(e)}")


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: str):
    """Get a specific conversation by ID."""
    try:
        conversation = db_manager.get_conversation(conversation_id)
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Get message count
        stats = db_manager.get_conversation_stats(conversation_id)
        
        return ConversationResponse(
            conversation_id=conversation.conversation_id,
            preferences=conversation.preferences,
            image_url=conversation.image_url,
            finished=conversation.finished,
            created_at=conversation.created_at.isoformat() if conversation.created_at else None,
            updated_at=conversation.updated_at.isoformat() if conversation.updated_at else None,
            message_count=stats['message_count']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting conversation: {str(e)}")


@router.put("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(conversation_id: str, conversation_update: ConversationUpdate):
    """Update a specific conversation."""
    try:
        updated_conversation = db_manager.update_conversation(
            conversation_id=conversation_id,
            preferences=conversation_update.preferences,
            image_url=conversation_update.image_url,
            finished=conversation_update.finished
        )
        
        if not updated_conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Get message count
        stats = db_manager.get_conversation_stats(conversation_id)
        
        return ConversationResponse(
            conversation_id=updated_conversation.conversation_id,
            preferences=updated_conversation.preferences,
            image_url=updated_conversation.image_url,
            finished=updated_conversation.finished,
            created_at=updated_conversation.created_at.isoformat() if updated_conversation.created_at else None,
            updated_at=updated_conversation.updated_at.isoformat() if updated_conversation.updated_at else None,
            message_count=stats['message_count']
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating conversation: {str(e)}")


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a specific conversation and all its messages."""
    try:
        deleted = db_manager.delete_conversation(conversation_id)
        
        if not deleted:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {"message": "Conversation deleted successfully", "conversation_id": conversation_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting conversation: {str(e)}")


@router.patch("/{conversation_id}/finish")
async def finish_conversation(conversation_id: str):
    """Mark a conversation as finished."""
    try:
        updated_conversation = db_manager.mark_conversation_finished(conversation_id)
        
        if not updated_conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {"message": "Conversation marked as finished", "conversation_id": conversation_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error finishing conversation: {str(e)}")


@router.patch("/{conversation_id}/reopen")
async def reopen_conversation(conversation_id: str):
    """Mark a conversation as not finished (reopen it)."""
    try:
        updated_conversation = db_manager.mark_conversation_unfinished(conversation_id)
        
        if not updated_conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        return {"message": "Conversation reopened", "conversation_id": conversation_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reopening conversation: {str(e)}")


@router.get("/{conversation_id}/stats")
async def get_conversation_stats(conversation_id: str):
    """Get statistics for a specific conversation."""
    try:
        # Check if conversation exists
        conversation = db_manager.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        stats = db_manager.get_conversation_stats(conversation_id)
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting conversation stats: {str(e)}")


@router.delete("")
async def delete_all_conversations():
    """Delete all conversations and their messages."""
    try:
        count = db_manager.delete_all_conversations()
        return {"message": f"Deleted {count} conversations and all their messages"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting all conversations: {str(e)}")


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: str,
    limit: Optional[int] = None
):
    """Get all messages for a specific conversation."""
    try:
        # Check if conversation exists
        conversation = db_manager.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Get messages for the conversation
        messages = db_manager.get_messages(conversation_id, limit=limit)
        
        # Convert to response format
        return [
            MessageResponse(
                message_id=message.message_id,
                conversation_id=message.conversation_id,
                sender=message.sender,
                message=message.message,
                image_url=message.image_url,
                created_at=message.created_at.isoformat() if message.created_at else None
            )
            for message in messages
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting conversation messages: {str(e)}")

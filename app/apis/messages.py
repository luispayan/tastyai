"""
Messages CRUD API endpoints.
"""

from fastapi import APIRouter, HTTPException

from app.database.database_manager import DatabaseManager
from app.core.orchestrator import AIOrchestrator
from .models import MessageCreate, MessageResponse

# Create router for messages
router = APIRouter(prefix="/messages", tags=["messages"])

# Database manager instance
db_manager = DatabaseManager()

# AI Orchestrator instance
orchestrator = AIOrchestrator()


@router.post("", response_model=dict)
async def create_message(message: MessageCreate):
    """Create a new message in a conversation and process it through the orchestrator."""
    try:
        # Check if conversation exists
        conversation = db_manager.get_conversation(message.conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Add the user message to the conversation
        created_message = db_manager.add_message(
            conversation_id=message.conversation_id,
            sender=message.sender,
            message=message.message,
            message_id=message.message_id
        )
        
        # If this is a user message, process it through the orchestrator
        if message.sender == "user":
            orchestrator_result = await orchestrator.handle_message(
                message=message.message,
                conversation_id=message.conversation_id
            )
            
            return {
                "user_message": MessageResponse(
                    message_id=created_message.message_id,
                    conversation_id=created_message.conversation_id,
                    sender=created_message.sender,
                    message=created_message.message,
                    image_url=created_message.image_url,
                    created_at=created_message.created_at.isoformat() if created_message.created_at else None
                ),
                "orchestrator_result": orchestrator_result
            }
        else:
            # For non-user messages, just return the created message
            return {
                "message": MessageResponse(
                    message_id=created_message.message_id,
                    conversation_id=created_message.conversation_id,
                    sender=created_message.sender,
                    message=created_message.message,
                    image_url=created_message.image_url,
                    created_at=created_message.created_at.isoformat() if created_message.created_at else None
                )
            }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating message: {str(e)}")


@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(message_id: str):
    """Get a specific message by ID."""
    try:
        message = db_manager.get_message(message_id)
        
        if not message:
            raise HTTPException(status_code=404, detail="Message not found")
        
        return MessageResponse(
            message_id=message.message_id,
            conversation_id=message.conversation_id,
            sender=message.sender,
            message=message.message,
            image_url=message.image_url,
            created_at=message.created_at.isoformat() if message.created_at else None
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting message: {str(e)}")


@router.delete("/{message_id}")
async def delete_message(message_id: str):
    """Delete a specific message."""
    try:
        deleted = db_manager.delete_message(message_id)
        
        if not deleted:
            raise HTTPException(status_code=404, detail="Message not found")
        
        return {"message": "Message deleted successfully", "message_id": message_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting message: {str(e)}")


@router.delete("")
async def delete_all_messages():
    """Delete all messages (keeps conversations)."""
    try:
        count = db_manager.delete_all_messages()
        return {"message": f"Deleted {count} messages"}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting all messages: {str(e)}")



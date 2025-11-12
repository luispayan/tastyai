"""
System API endpoints for health checks and database statistics.
"""

from fastapi import APIRouter, HTTPException
from datetime import datetime

from app.core.orchestrator import AIOrchestrator
from app.database.database_manager import DatabaseManager

# Create router for system endpoints
router = APIRouter(prefix="", tags=["system"])

# Global instances
orchestrator = AIOrchestrator()
db_manager = DatabaseManager()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "agents_loaded": len(orchestrator.agents)
    }


@router.get("/database/stats")
async def get_database_stats():
    """Get overall database statistics."""
    try:
        stats = db_manager.get_database_stats()
        return stats
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting database stats: {str(e)}")


# Special nested endpoint for conversation messages
# This is added here to maintain the /conversations/{id}/messages route structure
@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages_nested(conversation_id: str, limit: int = None):
    """Get all messages for a specific conversation (nested endpoint)."""
    try:
        # Check if conversation exists
        conversation = db_manager.get_conversation(conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        messages = db_manager.get_messages(conversation_id, limit=limit)
        
        return [
            {
                "message_id": msg.message_id,
                "conversation_id": msg.conversation_id,
                "sender": msg.sender,
                "message": msg.message,
                "image_url": msg.image_url,
                "created_at": msg.created_at.isoformat() if msg.created_at else None
            }
            for msg in messages
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting conversation messages: {str(e)}")

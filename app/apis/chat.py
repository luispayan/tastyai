"""
Chat streaming API endpoints that integrate with the orchestrator.
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
import asyncio
from typing import Dict, Any

from app.core.orchestrator import AIOrchestrator
from app.database.database_manager import DatabaseManager

# Create router for chat endpoints
router = APIRouter(prefix="/chat", tags=["chat"])

# Initialize orchestrator and database manager
orchestrator = AIOrchestrator()
db_manager = DatabaseManager()


class ChatMessage(BaseModel):
    message: str
    conversation_id: str = None


async def create_or_get_conversation(message: str) -> str:
    """Create a new conversation or return existing conversation ID."""
    # For now, create a new conversation for each session
    # In production, you might want to pass conversation_id from frontend
    import uuid
    conversation_id = f"chat_{uuid.uuid4().hex[:8]}"
    
    try:
        conversation = db_manager.create_conversation(
            conversation_id=conversation_id,
            preferences=[]
        )
        return conversation.conversation_id
    except Exception:
        # If conversation exists, return it
        return conversation_id


async def stream_orchestrator_response(message: str, conversation_id: str):
    """Stream responses from the orchestrator in Server-Sent Events format."""
    try:
        # Add user message to conversation first
        db_manager.add_message(
            conversation_id=conversation_id,
            sender="user",
            message=message
        )
        
        # Process through orchestrator
        result = await orchestrator.handle_message(message, conversation_id)
        
        if not result.get("success", False):
            # Stream error response
            error_data = {
                "type": "chunk",
                "content": f"I apologize, but I encountered an error: {result.get('error', 'Unknown error')}"
            }
            yield f"data: {json.dumps(error_data)}\n\n"
            yield f"data: {json.dumps({'type': 'end'})}\n\n"
            return
        
        # Stream each response from the orchestrator
        responses = result.get("responses", [])
        
        for response in responses:
            response_type = response.get("type")
            message_content = response.get("message", "")
            
            if response_type == "status":
                # Stream status updates
                status_data = {
                    "type": "status",
                    "content": message_content
                }
                yield f"data: {json.dumps(status_data)}\n\n"
                # Small delay for better UX
                await asyncio.sleep(0.5)
                
            elif response_type == "recipe_details":
                # Stream recipe details as main content
                words = message_content.split()
                
                for i, word in enumerate(words):
                    chunk_data = {
                        "type": "chunk",
                        "content": word + (" " if i < len(words) - 1 else "")
                    }
                    yield f"data: {json.dumps(chunk_data)}\n\n"
                    # Small delay between words for typing effect
                    await asyncio.sleep(0.05)
                    
            elif response_type == "final_response":
                # Handle final response - create separate message if it has an image
                if response.get("image_url"):
                    # Signal to create a new message for the image
                    new_message_data = {
                        "type": "new_message",
                        "message_id": response.get("message_id", ""),
                        "content": message_content,
                        "image_url": response["image_url"],
                        "selected_recipe": response.get("selected_recipe", "")
                    }
                    yield f"data: {json.dumps(new_message_data)}\n\n"
                else:
                    # Stream as regular content if no image  
                    words = message_content.split()
                    
                    for i, word in enumerate(words):
                        chunk_data = {
                            "type": "chunk", 
                            "content": word + (" " if i < len(words) - 1 else "")
                        }
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                        await asyncio.sleep(0.05)
        
        # Send conversation status if finished
        if result.get("conversation_finished", False):
            finished_data = {
                "type": "conversation_finished",
                "message": "Recipe selection complete! This conversation has ended."
            }
            yield f"data: {json.dumps(finished_data)}\n\n"
        
        # Send completion signal
        yield f"data: {json.dumps({'type': 'end'})}\n\n"
        
    except Exception as e:
        # Stream error response
        error_data = {
            "type": "chunk", 
            "content": f"I apologize, but I encountered an unexpected error. Please try again."
        }
        yield f"data: {json.dumps(error_data)}\n\n"
        yield f"data: {json.dumps({'type': 'end'})}\n\n"


@router.post("/stream")
async def chat_stream(chat_message: ChatMessage):
    """Stream chat responses using the orchestrator."""
    try:
        # Get or create conversation ID
        if chat_message.conversation_id:
            conversation_id = chat_message.conversation_id
        else:
            conversation_id = await create_or_get_conversation(chat_message.message)
        
        # Return streaming response
        return StreamingResponse(
            stream_orchestrator_response(chat_message.message, conversation_id),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat streaming error: {str(e)}")


@router.post("/message")
async def chat_message_direct(chat_message: ChatMessage):
    """Direct chat message endpoint (non-streaming) that returns the full orchestrator result."""
    try:
        # Get or create conversation ID  
        if chat_message.conversation_id:
            conversation_id = chat_message.conversation_id
        else:
            conversation_id = await create_or_get_conversation(chat_message.message)
        
        # Add user message to conversation
        user_msg = db_manager.add_message(
            conversation_id=conversation_id,
            sender="user", 
            message=chat_message.message
        )
        
        # Process through orchestrator
        result = await orchestrator.handle_message(chat_message.message, conversation_id)
        
        return {
            "conversation_id": conversation_id,
            "user_message_id": user_msg.message_id,
            "orchestrator_result": result,
            "success": result.get("success", False)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat message error: {str(e)}")


@router.get("/conversation/{conversation_id}/messages")
async def get_chat_messages(conversation_id: str):
    """Get all messages for a conversation (convenience endpoint)."""
    try:
        messages = db_manager.get_messages(conversation_id)
        
        formatted_messages = []
        for msg in messages:
            formatted_messages.append({
                "message_id": msg.message_id,
                "sender": msg.sender,
                "message": msg.message,
                "created_at": msg.created_at.isoformat() if msg.created_at else None
            })
        
        return {
            "conversation_id": conversation_id,
            "messages": formatted_messages,
            "total_messages": len(formatted_messages)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting chat messages: {str(e)}")

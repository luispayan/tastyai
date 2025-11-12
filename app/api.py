"""
FastAPI integration for the AI Agent System.
This module provides REST API endpoints for the orchestrator and agents.
Refactored into modular structure with separate API modules.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from app.apis import (
    conversations_router, 
    messages_router, 
    agents_router, 
    system_router
)
from app.apis.chat import router as chat_router


# Initialize FastAPI app
app = FastAPI(
    title="AI Agent System API",
    description="REST API for AI agents including text analysis, content generation, image generation, and conversation management",
    version="2.0.0"
)

# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Frontend dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers from separate modules
app.include_router(system_router)
app.include_router(agents_router)  
app.include_router(conversations_router)
app.include_router(messages_router)
app.include_router(chat_router)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "AI Agent System API",
        "version": "2.0.0",
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "system": {
                "health": "/health",
                "database_stats": "/database/stats"
            },
            "agents": {
                "list_agents": "/agents",
                "task": "/agents/task",
                "combined_task": "/agents/combined-task",
                "text_analysis": "/agents/text-analysis",
                "content_generation": "/agents/content-generation",
                "image_generation": "/agents/image-generation",
                "analyze_and_generate": "/agents/analyze-and-generate",
                "content_and_image": "/agents/content-and-image",
                "ultimate_workflow": "/agents/ultimate-workflow",
                "background_task": "/agents/background-task"
            },
            "conversations": {
                "create": "POST /conversations",
                "list": "GET /conversations",
                "get": "GET /conversations/{id}",
                "update": "PUT /conversations/{id}",
                "delete": "DELETE /conversations/{id}",
                "finish": "PATCH /conversations/{id}/finish",
                "reopen": "PATCH /conversations/{id}/reopen",
                "stats": "GET /conversations/{id}/stats",
                "messages": "GET /conversations/{id}/messages",
                "delete_all": "DELETE /conversations"
            },
            "messages": {
                "create": "POST /messages",
                "get": "GET /messages/{id}",
                "delete": "DELETE /messages/{id}",
                "delete_all": "DELETE /messages"
            }
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    print("Starting AI Agent System API...")
    print("Available endpoint groups:")
    print("=== System Endpoints ===")
    print("- GET    /health - Health check")
    print("- GET    /database/stats - Database statistics")
    print("=== Agent Endpoints ===")
    print("- GET    /agents - Get agent information")
    print("- POST   /agents/task - Process single task")
    print("- POST   /agents/combined-task - Process multiple tasks")
    print("- POST   /agents/text-analysis - Analyze text")
    print("- POST   /agents/content-generation - Generate content")
    print("- POST   /agents/image-generation - Generate images")
    print("- POST   /agents/analyze-and-generate - Text analysis + content generation")
    print("- POST   /agents/content-and-image - Content generation + image generation")
    print("- POST   /agents/ultimate-workflow - All three agents (text, content, image)")
    print("- POST   /agents/background-task - Background task processing")
    print("=== Conversation CRUD Endpoints ===")
    print("- POST   /conversations - Create conversation")
    print("- GET    /conversations - List conversations")
    print("- GET    /conversations/{id} - Get conversation by ID")
    print("- PUT    /conversations/{id} - Update conversation")
    print("- DELETE /conversations/{id} - Delete conversation")
    print("- PATCH  /conversations/{id}/finish - Mark conversation as finished")
    print("- PATCH  /conversations/{id}/reopen - Reopen conversation")
    print("- GET    /conversations/{id}/stats - Get conversation statistics")
    print("- GET    /conversations/{id}/messages - Get conversation messages")
    print("- DELETE /conversations - Delete all conversations")
    print("=== Message CRUD Endpoints ===")
    print("- POST   /messages - Create message")
    print("- GET    /messages/{id} - Get message by ID")
    print("- DELETE /messages/{id} - Delete message")
    print("- DELETE /messages - Delete all messages")
    
    uvicorn.run(
        "app.api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )

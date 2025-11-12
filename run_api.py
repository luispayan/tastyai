#!/usr/bin/env python3
"""
Launcher script for the AI Agent System API.
Run this from the project root directory.
"""

import uvicorn
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

if __name__ == "__main__":
    print("🚀 Starting AI Agent System API...")
    print("📍 Server will be available at: http://localhost:8001")
    print("📚 API Documentation: http://localhost:8001/docs")
    print("🔧 Admin Interface: http://localhost:8001/redoc")
    print("\nAvailable endpoints:")
    print("- GET  /agents - Get agent information")
    print("- POST /task - Process single task") 
    print("- POST /combined-task - Process multiple tasks")
    print("- POST /text-analysis - Analyze text")
    print("- POST /content-generation - Generate content")
    print("- POST /image-generation - Generate images")
    print("- POST /analyze-and-generate - Text analysis + content generation")
    print("- POST /content-and-image - Content generation + image generation")
    print("- POST /ultimate-workflow - All three agents (text, content, image)")
    print("- GET  /health - Health check")
    print("\n" + "="*60)
    
    uvicorn.run(
        "app.api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )

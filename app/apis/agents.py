"""
AI Agents API endpoints.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any

from app.core.orchestrator import AIOrchestrator, TaskType
from .models import (
    TaskRequest,
    CombinedTaskRequest, 
    TextAnalysisRequest,
    ContentGenerationRequest,
    AnalyzeAndGenerateRequest,
    ImageGenerationRequest,
    CreateContentAndImageRequest,
    UltimateWorkflowRequest
)

# Create router for agents
router = APIRouter(prefix="/agents", tags=["agents"])

# Global orchestrator instance
orchestrator = AIOrchestrator()


@router.get("")
async def get_agents():
    """Get information about available agents."""
    try:
        return orchestrator.get_available_agents()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving agents: {str(e)}")


@router.post("/task")
async def process_task(request: TaskRequest):
    """Process a single task using the orchestrator."""
    try:
        result = await orchestrator.process_task(
            request.task_type,
            request.input_data
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing task: {str(e)}")


@router.post("/combined-task")
async def process_combined_task(request: CombinedTaskRequest):
    """Process multiple tasks in parallel."""
    try:
        result = await orchestrator.process_combined_task(request.tasks)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing combined tasks: {str(e)}")


@router.post("/text-analysis")
async def analyze_text(request: TextAnalysisRequest):
    """Convenient endpoint for text analysis."""
    try:
        result = await orchestrator.process_task(
            TaskType.RECIPES_FINDER.value,
            {"query": request.text}
        )
        
        if "error" in result.get("result", {}):
            raise HTTPException(status_code=400, detail=result["result"]["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing text: {str(e)}")


@router.post("/content-generation")
async def generate_content(request: ContentGenerationRequest):
    """Convenient endpoint for content generation."""
    try:
        result = await orchestrator.process_task(
            TaskType.CONTENT_GENERATION.value,
            {
                "content_type": request.content_type,
                "topic": request.topic,
                "length": request.length,
                "style": request.style
            }
        )
        
        if "error" in result.get("result", {}):
            raise HTTPException(status_code=400, detail=result["result"]["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating content: {str(e)}")


@router.post("/analyze-and-generate")
async def analyze_and_generate(request: AnalyzeAndGenerateRequest):
    """Combined workflow: analyze text and generate content."""
    try:
        result = await orchestrator.analyze_and_generate(
            request.text,
            request.content_topic
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in combined workflow: {str(e)}")


@router.post("/image-generation")
async def generate_image(request: ImageGenerationRequest):
    """Convenient endpoint for image generation."""
    try:
        result = await orchestrator.process_task(
            TaskType.IMAGE_GENERATION.value,
            {
                "prompt": request.prompt,
                "size": request.size,
                "quality": request.quality,
                "style": request.style,
                "model": request.model
            }
        )
        
        if "error" in result.get("result", {}):
            raise HTTPException(status_code=400, detail=result["result"]["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating image: {str(e)}")


@router.post("/content-and-image")
async def create_content_and_image(request: CreateContentAndImageRequest):
    """Combined workflow: generate content and create an image."""
    try:
        result = await orchestrator.create_content_and_image(
            request.topic,
            request.image_prompt
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in content and image workflow: {str(e)}")


@router.post("/ultimate-workflow")
async def ultimate_workflow(request: UltimateWorkflowRequest):
    """Ultimate workflow: analyze text, generate content, and create an image."""
    try:
        result = await orchestrator.analyze_generate_and_visualize(
            request.text,
            request.content_topic,
            request.image_prompt
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error in ultimate workflow: {str(e)}")


@router.post("/background-task")
async def create_background_task(
    background_tasks: BackgroundTasks,
    request: TaskRequest
):
    """Example of running a task in the background."""
    
    def process_background_task(task_type: str, input_data: Dict[str, Any]):
        """Background task processor."""
        # In a real application, you might save results to a database
        # or send notifications when the task completes
        print(f"Processing background task: {task_type}")
        # You would use asyncio.run() here to run the async function
        
    background_tasks.add_task(
        process_background_task,
        request.task_type,
        request.input_data
    )
    
    return {
        "message": "Background task started",
        "task_type": request.task_type,
        "timestamp": str(request)  # Using str() instead of datetime for simplicity
    }

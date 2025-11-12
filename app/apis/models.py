"""
Shared Pydantic models for API endpoints.
"""

from pydantic import BaseModel
from typing import Dict, Any, List, Optional


# Agent-related models
class TaskRequest(BaseModel):
    task_type: str
    input_data: Dict[str, Any]


class CombinedTaskRequest(BaseModel):
    tasks: List[Dict[str, Any]]


class TextAnalysisRequest(BaseModel):
    text: str
    task: str = "sentiment"  # sentiment, summary, classify


class ContentGenerationRequest(BaseModel):
    content_type: str = "article"  # story, article, description, marketing
    topic: str
    length: str = "medium"  # short, medium, long
    style: str = "professional"


class AnalyzeAndGenerateRequest(BaseModel):
    text: str
    content_topic: str


class ImageGenerationRequest(BaseModel):
    prompt: str
    size: str = "1024x1024"  # 1024x1024, 1792x1024, 1024x1792
    quality: str = "standard"  # standard, hd
    style: str = "vivid"  # vivid, natural
    model: str = "dall-e-3"  # dall-e-2, dall-e-3


class CreateContentAndImageRequest(BaseModel):
    topic: str
    image_prompt: str


class UltimateWorkflowRequest(BaseModel):
    text: str
    content_topic: str
    image_prompt: str


# Conversation CRUD models
class ConversationCreate(BaseModel):
    preferences: List[str]
    image_url: Optional[str] = None
    finished: bool = False
    conversation_id: Optional[str] = None


class ConversationUpdate(BaseModel):
    preferences: Optional[List[str]] = None
    image_url: Optional[str] = None
    finished: Optional[bool] = None


class ConversationResponse(BaseModel):
    conversation_id: str
    preferences: List[str]
    image_url: Optional[str] = None
    finished: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    message_count: Optional[int] = None


# Message CRUD models
class MessageCreate(BaseModel):
    conversation_id: str
    sender: str
    message: str
    message_id: Optional[str] = None


class MessageUpdate(BaseModel):
    sender: Optional[str] = None
    message: Optional[str] = None


class MessageResponse(BaseModel):
    message_id: str
    conversation_id: str
    sender: str
    message: str
    image_url: Optional[str] = None
    created_at: Optional[str] = None

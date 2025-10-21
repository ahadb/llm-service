"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# Message Schemas
class MessageBase(BaseModel):
    """Base message schema."""
    content: str = Field(..., min_length=1, max_length=10000)


class MessageCreate(MessageBase):
    """Schema for creating a new message."""
    pass


class MessageResponse(MessageBase):
    """Schema for message response."""
    id: int
    conversation_id: int
    role: str
    tokens_used: int
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# Conversation Schemas
class ConversationBase(BaseModel):
    """Base conversation schema."""
    title: Optional[str] = Field(None, max_length=500)


class ConversationCreate(ConversationBase):
    """Schema for creating a new conversation."""
    user_id: str = Field(..., min_length=1, max_length=255)


class ConversationResponse(ConversationBase):
    """Schema for conversation response."""
    id: int
    user_id: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ConversationWithMessages(ConversationResponse):
    """Schema for conversation with messages."""
    messages: list[MessageResponse] = []


# Chat Schemas
class ChatRequest(BaseModel):
    """Schema for chat request."""
    message: str = Field(..., min_length=1, max_length=10000)
    conversation_id: Optional[int] = None
    user_id: str = Field(..., min_length=1, max_length=255)


class ChatResponse(BaseModel):
    """Schema for chat response."""
    conversation_id: int
    user_message: MessageResponse
    assistant_message: MessageResponse
    cached: bool = False
    
    model_config = ConfigDict(from_attributes=True)


# List Responses
class ConversationListResponse(BaseModel):
    """Schema for paginated conversation list."""
    conversations: list[ConversationResponse]
    total: int
    page: int
    page_size: int


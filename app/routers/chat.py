"""Chat router with API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request

from app.database import get_db
from app.dependencies import get_rate_limiter, RateLimiter
from app.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationResponse,
    ConversationWithMessages,
    ConversationListResponse,
    MessageResponse
)
from app.services.chat_service import chat_service
from app.cache import cache_service

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: Request,
    chat_request: ChatRequest,
    limiter: RateLimiter = Depends(get_rate_limiter)
):
    """
    Send a chat message and receive a response.
     
    - **message**: The user's message content
    - **conversation_id**: Optional ID of an existing conversation
    - **user_id**: User identifier for rate limiting and conversation management
    """
    # Check rate limit
    await limiter.check_rate_limit(request, chat_request.user_id)
    
    try:
        with get_db() as connection:
            response = await chat_service.process_chat_message(
                connection=connection,
                user_id=chat_request.user_id,
                message_content=chat_request.message,
                conversation_id=chat_request.conversation_id
            )
            return response
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    user_id: str,
    page: int = 1,
    page_size: int = 20
):
    """
    List all conversations for a user.
    
    - **user_id**: User identifier
    - **page**: Page number (starting from 1)
    - **page_size**: Number of conversations per page (max 100)
    """
    if page < 1:
        raise HTTPException(status_code=400, detail="Page must be >= 1")
    if page_size < 1 or page_size > 100:
        raise HTTPException(status_code=400, detail="Page size must be between 1 and 100")
    
    skip = (page - 1) * page_size
    
    with get_db() as connection:
        conversations, total = chat_service.list_conversations(
            connection=connection,
            user_id=user_id,
            skip=skip,
            limit=page_size
        )
    
    return ConversationListResponse(
        conversations=[ConversationResponse(**c) for c in conversations],
        total=total,
        page=page,
        page_size=page_size
    )


@router.get("/conversations/{conversation_id}", response_model=ConversationWithMessages)
async def get_conversation(
    conversation_id: int,
    user_id: str
):
    """
    Get a specific conversation with all its messages.
    
    - **conversation_id**: Conversation ID
    - **user_id**: User identifier
    """
    with get_db() as connection:
        conversation = chat_service.get_conversation_with_messages(
            connection, conversation_id, user_id
        )
    
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    # Convert messages to MessageResponse objects
    conversation['messages'] = [MessageResponse(**msg) for msg in conversation['messages']]
    
    return ConversationWithMessages(**conversation)


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    user_id: str
):
    """
    Delete a conversation and all its messages.
    
    - **conversation_id**: Conversation ID
    - **user_id**: User identifier
    """
    with get_db() as connection:
        deleted = chat_service.delete_conversation(connection, conversation_id, user_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {"message": "Conversation deleted successfully"}


@router.get("/cache/stats")
async def get_cache_stats():
    """
    Get cache statistics.
    
    Returns information about cache usage and hit rates.
    """
    return cache_service.get_stats()


@router.post("/cache/invalidate")
async def invalidate_cache():
    """
    Invalidate all cached responses.
    
    Useful for clearing cache during development or after model changes.
    """
    deleted = cache_service.invalidate()
    return {
        "message": "Cache invalidated successfully",
        "deleted_entries": deleted
    }

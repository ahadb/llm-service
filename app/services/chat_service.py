"""Chat service for business logic using raw SQL queries."""

from typing import Optional, List, Dict, Any
from datetime import datetime

from app.schemas import (
    MessageResponse,
    ChatResponse
)
from app.services.llm_service import llm_service
from app.database import execute_query, execute_one


class ChatService:
    """Service for handling chat business logic with raw SQL."""
    
    @staticmethod
    async def create_conversation(
        connection,
        user_id: str,
        title: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new conversation.
        
        Args:
            connection: Database connection
            user_id: User identifier
            title: Optional conversation title
            
        Returns:
            Created conversation as dict
        """
        query = """
            INSERT INTO conversations (user_id, title)
            VALUES (%s, %s)
            RETURNING id, user_id, title, created_at, updated_at
        """
        result = execute_one(connection, query, (user_id, title))
        return dict(result)
    
    @staticmethod
    def get_conversation(
        connection,
        conversation_id: int,
        user_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get a conversation by ID for a specific user.
        
        Args:
            connection: Database connection
            conversation_id: Conversation ID
            user_id: User identifier
            
        Returns:
            Conversation dict or None if not found
        """
        query = """
            SELECT id, user_id, title, created_at, updated_at
            FROM conversations
            WHERE id = %s AND user_id = %s
        """
        result = execute_one(connection, query, (conversation_id, user_id))
        return dict(result) if result else None
    
    @staticmethod
    def list_conversations(
        connection,
        user_id: str,
        skip: int = 0,
        limit: int = 20
    ) -> tuple[List[Dict[str, Any]], int]:
        """
        List conversations for a user.
        
        Args:
            connection: Database connection
            user_id: User identifier
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            Tuple of (conversations list, total_count)
        """
        # Get total count
        count_query = """
            SELECT COUNT(*) as count
            FROM conversations
            WHERE user_id = %s
        """
        count_result = execute_one(connection, count_query, (user_id,))
        total = count_result['count'] if count_result else 0
        
        # Get conversations
        query = """
            SELECT id, user_id, title, created_at, updated_at
            FROM conversations
            WHERE user_id = %s
            ORDER BY updated_at DESC
            LIMIT %s OFFSET %s
        """
        results = execute_query(connection, query, (user_id, limit, skip))
        conversations = [dict(row) for row in results]
        
        return conversations, total
    
    @staticmethod
    def delete_conversation(
        connection,
        conversation_id: int,
        user_id: str
    ) -> bool:
        """
        Delete a conversation.
        
        Args:
            connection: Database connection
            conversation_id: Conversation ID
            user_id: User identifier
            
        Returns:
            True if deleted, False if not found
        """
        query = """
            DELETE FROM conversations
            WHERE id = %s AND user_id = %s
        """
        execute_query(connection, query, (conversation_id, user_id), fetch=False)
        
        # Check if any row was deleted by checking if conversation exists
        check_query = """
            SELECT id FROM conversations WHERE id = %s
        """
        result = execute_one(connection, check_query, (conversation_id,))
        return result is None
    
    @staticmethod
    def create_message(
        connection,
        conversation_id: int,
        role: str,
        content: str,
        tokens_used: int = 0
    ) -> Dict[str, Any]:
        """
        Create a new message in a conversation.
        
        Args:
            connection: Database connection
            conversation_id: Conversation ID
            role: Message role ('user' or 'assistant')
            content: Message content
            tokens_used: Number of tokens used
            
        Returns:
            Created message as dict
        """
        query = """
            INSERT INTO messages (conversation_id, role, content, tokens_used)
            VALUES (%s, %s, %s, %s)
            RETURNING id, conversation_id, role, content, tokens_used, created_at
        """
        result = execute_one(connection, query, (conversation_id, role, content, tokens_used))
        
        # Update conversation's updated_at timestamp
        update_query = """
            UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """
        execute_query(connection, update_query, (conversation_id,), fetch=False)
        
        return dict(result)
    
    @staticmethod
    def get_conversation_messages(
        connection,
        conversation_id: int
    ) -> List[Dict[str, Any]]:
        """
        Get all messages in a conversation.
        
        Args:
            connection: Database connection
            conversation_id: Conversation ID
            
        Returns:
            List of messages ordered by creation time
        """
        query = """
            SELECT id, conversation_id, role, content, tokens_used, created_at
            FROM messages
            WHERE conversation_id = %s
            ORDER BY created_at ASC
        """
        results = execute_query(connection, query, (conversation_id,))
        return [dict(row) for row in results]
    
    @staticmethod
    def get_conversation_with_messages(
        connection,
        conversation_id: int,
        user_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get a conversation with all its messages.
        
        Args:
            connection: Database connection
            conversation_id: Conversation ID
            user_id: User identifier
            
        Returns:
            Conversation dict with messages, or None if not found
        """
        conversation = ChatService.get_conversation(connection, conversation_id, user_id)
        
        if not conversation:
            return None
        
        messages = ChatService.get_conversation_messages(connection, conversation_id)
        conversation['messages'] = messages
        
        return conversation
    
    @staticmethod
    async def process_chat_message(
        connection,
        user_id: str,
        message_content: str,
        conversation_id: Optional[int] = None
    ) -> ChatResponse:
        """
        Process a chat message and generate a response.
        
        Args:
            connection: Database connection
            user_id: User identifier
            message_content: User's message content
            conversation_id: Optional existing conversation ID
            
        Returns:
            ChatResponse with user and assistant messages
        """
        # Create or get conversation
        if conversation_id:
            conversation = ChatService.get_conversation(connection, conversation_id, user_id)
            if not conversation:
                raise ValueError("Conversation not found")
        else:
            # Generate title from first message
            title = await llm_service.generate_title(message_content)
            conversation = await ChatService.create_conversation(connection, user_id, title)
            conversation_id = conversation['id']
        
        # Save user message
        user_message = ChatService.create_message(
            connection,
            conversation_id,
            "user",
            message_content
        )
        
        # Get conversation history for context
        messages = ChatService.get_conversation_messages(connection, conversation_id)
        
        # Prepare messages for LLM (excluding the current user message we just saved)
        llm_messages = []
        for msg in messages[:-1]:  # All messages except the last one we just added
            llm_messages.append({
                "role": msg['role'],
                "content": msg['content']
            })
        
        # Add the current user message
        llm_messages.append({
            "role": "user",
            "content": message_content
        })
        
        # Generate LLM response
        assistant_content, tokens_used, from_cache = await llm_service.generate_response(llm_messages)
        
        # Save assistant message
        assistant_message = ChatService.create_message(
            connection,
            conversation_id,
            "assistant",
            assistant_content,
            tokens_used
        )
        
        return ChatResponse(
            conversation_id=conversation_id,
            user_message=MessageResponse(**user_message),
            assistant_message=MessageResponse(**assistant_message),
            cached=from_cache
        )


# Global chat service instance
chat_service = ChatService()

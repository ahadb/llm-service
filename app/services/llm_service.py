"""LLM service for OpenAI API interactions."""

from typing import List, Dict, Tuple
from openai import OpenAI

from app.config import settings
from app.cache import cache_service


class LLMService:
    """Service for handling LLM API calls."""
    
    def __init__(self):
        """Initialize OpenAI client."""
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.max_tokens = settings.max_tokens
        self.temperature = settings.temperature
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = None,
        temperature: float = None,
        use_cache: bool = True
    ) -> Tuple[str, int, bool]:
        """
        Generate a response from the LLM with caching support.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            max_tokens: Maximum tokens to generate (overrides default)
            temperature: Temperature for generation (overrides default)
            use_cache: Whether to use cache (default: True)
            
        Returns:
            Tuple of (response_content, tokens_used, from_cache)
        """
        actual_temp = temperature or self.temperature
        actual_max_tokens = max_tokens or self.max_tokens
        
        # Check cache first (if enabled)
        if use_cache and settings.cache_enabled:
            cached = cache_service.get(messages, self.model, actual_temp)
            if cached:
                return cached["response"], cached["tokens_used"], True
        
        # Cache miss or disabled - call OpenAI
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=actual_max_tokens,
                temperature=actual_temp
            )
            
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            
            # Store in cache
            if use_cache and settings.cache_enabled:
                cache_service.set(
                    messages, 
                    self.model, 
                    actual_temp, 
                    content, 
                    tokens_used
                )
            
            return content, tokens_used, False
            
        except Exception as e:
            raise Exception(f"LLM API error: {str(e)}")
    
    async def generate_title(self, first_message: str) -> str:
        """
        Generate a conversation title from the first message.
        
        Args:
            first_message: The first user message in the conversation
            
        Returns:
            Generated title (max 50 characters)
        """
        try:
            messages = [
                {
                    "role": "system",
                    "content": "Generate a short, descriptive title (max 50 characters) for a conversation that starts with the following message. Return only the title, nothing else."
                },
                {
                    "role": "user",
                    "content": first_message[:500]  # Limit input to save tokens
                }
            ]
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=20,
                temperature=0.7
            )
            
            title = response.choices[0].message.content.strip()
            # Ensure title is not too long
            if len(title) > 50:
                title = title[:47] + "..."
                
            return title
            
        except Exception as e:
            # Fallback to truncated first message
            return first_message[:50] + "..." if len(first_message) > 50 else first_message


# Global LLM service instance
llm_service = LLMService()


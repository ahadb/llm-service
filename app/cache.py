"""Cache service for LLM responses using Redis."""

import json
import hashlib
from typing import Optional, Any
from redis import Redis
from app.config import settings


class CacheService:
    """Service for caching LLM responses."""
    
    def __init__(self):
        """Initialize Redis connection."""
        self.redis_client: Optional[Redis] = None
        self.enabled = False
        
        try:
            self.redis_client = Redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=5
            )
            self.redis_client.ping()
            self.enabled = True
            print("✅ Cache service initialized successfully")
        except Exception as e:
            print(f"⚠️  Warning: Cache disabled - Redis connection failed: {e}")
            self.redis_client = None
    
    def _generate_cache_key(self, messages: list, model: str, temperature: float) -> str:
        """
        Generate a unique cache key based on messages and parameters.
        
        Args:
            messages: List of conversation messages
            model: Model name
            temperature: Temperature setting
            
        Returns:
            Cache key string
        """
        # Create a deterministic string from messages
        messages_str = json.dumps(messages, sort_keys=True)
        params_str = f"{model}:{temperature}"
        combined = f"{messages_str}:{params_str}"
        
        # Generate hash
        cache_key = hashlib.sha256(combined.encode()).hexdigest()
        return f"llm:cache:{cache_key}"
    
    def get(self, messages: list, model: str, temperature: float) -> Optional[dict]:
        """
        Get cached response if available.
        
        Args:
            messages: List of conversation messages
            model: Model name
            temperature: Temperature setting
            
        Returns:
            Cached response dict or None
        """
        if not self.enabled:
            return None
        
        try:
            cache_key = self._generate_cache_key(messages, model, temperature)
            cached_data = self.redis_client.get(cache_key)
            
            if cached_data:
                print(f"✅ Cache HIT: {cache_key[:16]}...")
                return json.loads(cached_data)
            else:
                print(f"❌ Cache MISS: {cache_key[:16]}...")
                return None
                
        except Exception as e:
            print(f"⚠️  Cache get error: {e}")
            return None
    
    def set(
        self, 
        messages: list, 
        model: str, 
        temperature: float, 
        response: str, 
        tokens_used: int,
        ttl: int = None
    ) -> bool:
        """
        Store response in cache.
        
        Args:
            messages: List of conversation messages
            model: Model name
            temperature: Temperature setting
            response: LLM response content
            tokens_used: Number of tokens used
            ttl: Time to live in seconds (default from config)
            
        Returns:
            True if cached successfully, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            cache_key = self._generate_cache_key(messages, model, temperature)
            cache_data = {
                "response": response,
                "tokens_used": tokens_used,
                "model": model,
                "cached_at": self.redis_client.time()[0]  # Redis server time
            }
            
            # Use configured TTL or default
            ttl_seconds = ttl or settings.cache_ttl_seconds
            
            # Store in Redis with expiration
            self.redis_client.setex(
                cache_key,
                ttl_seconds,
                json.dumps(cache_data)
            )
            
            print(f"💾 Cached response: {cache_key[:16]}... (TTL: {ttl_seconds}s)")
            return True
            
        except Exception as e:
            print(f"⚠️  Cache set error: {e}")
            return False
    
    def invalidate(self, pattern: str = "llm:cache:*") -> int:
        """
        Invalidate cache entries matching pattern.
        
        Args:
            pattern: Redis key pattern to match
            
        Returns:
            Number of keys deleted
        """
        if not self.enabled:
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                deleted = self.redis_client.delete(*keys)
                print(f"🗑️  Invalidated {deleted} cache entries")
                return deleted
            return 0
        except Exception as e:
            print(f"⚠️  Cache invalidate error: {e}")
            return 0
    
    def get_stats(self) -> dict:
        """
        Get cache statistics.
        
        Returns:
            Dict with cache stats
        """
        if not self.enabled:
            return {"enabled": False}
        
        try:
            cache_keys = self.redis_client.keys("llm:cache:*")
            return {
                "enabled": True,
                "total_cached_responses": len(cache_keys),
                "redis_info": {
                    "used_memory_human": self.redis_client.info("memory").get("used_memory_human"),
                    "connected_clients": self.redis_client.info("clients").get("connected_clients")
                }
            }
        except Exception as e:
            return {"enabled": True, "error": str(e)}


# Global cache service instance
cache_service = CacheService()


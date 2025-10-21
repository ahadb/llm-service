"""Application dependencies including rate limiting."""

import time
from typing import Optional
from fastapi import HTTPException, Request
from redis import Redis
from app.config import settings


class RateLimiter:
    """Rate limiter using Redis for distributed rate limiting."""
    
    def __init__(self):
        """Initialize Redis connection."""
        self.redis_client: Optional[Redis] = None
        try:
            self.redis_client = Redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=5
            )
            self.redis_client.ping()
        except Exception as e:
            print(f"Warning: Redis connection failed: {e}. Rate limiting will be disabled.")
            self.redis_client = None
    
    async def check_rate_limit(self, request: Request, user_id: str) -> None:
        """
        Check if the request is within rate limits.
        
        Args:
            request: FastAPI request object
            user_id: User identifier for rate limiting
            
        Raises:
            HTTPException: If rate limit is exceeded
        """
        if not self.redis_client:
            # Rate limiting disabled if Redis is unavailable
            return
        
        current_time = int(time.time())
        
        # Check per-minute limit
        minute_key = f"rate_limit:{user_id}:minute:{current_time // 60}"
        minute_count = self.redis_client.get(minute_key)
        
        if minute_count and int(minute_count) >= settings.rate_limit_per_minute:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Maximum {settings.rate_limit_per_minute} requests per minute."
            )
        
        # Check per-hour limit
        hour_key = f"rate_limit:{user_id}:hour:{current_time // 3600}"
        hour_count = self.redis_client.get(hour_key)
        
        if hour_count and int(hour_count) >= settings.rate_limit_per_hour:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Maximum {settings.rate_limit_per_hour} requests per hour."
            )
        
        # Increment counters
        pipe = self.redis_client.pipeline()
        pipe.incr(minute_key)
        pipe.expire(minute_key, 60)
        pipe.incr(hour_key)
        pipe.expire(hour_key, 3600)
        pipe.execute()


# Global rate limiter instance
rate_limiter = RateLimiter()


async def get_rate_limiter():
    """Dependency for rate limiter."""
    return rate_limiter


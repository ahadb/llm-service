"""Unit tests for cache service."""

import json
import pytest
from unittest.mock import patch, MagicMock

from app.cache import CacheService, cache_service


class TestCacheService:
    """Test suite for CacheService class."""
    
    def test_cache_key_generation_consistency(self, cache_service_with_mock_redis, sample_messages):
        """Test that same inputs generate same cache key."""
        cache = cache_service_with_mock_redis
        
        key1 = cache._generate_cache_key(sample_messages, "gpt-3.5-turbo", 0.7)
        key2 = cache._generate_cache_key(sample_messages, "gpt-3.5-turbo", 0.7)
        
        assert key1 == key2
        assert key1.startswith("llm:cache:")
        assert len(key1) == 74  # "llm:cache:" + 64 char SHA256 hash
    
    def test_cache_key_different_for_different_messages(self, cache_service_with_mock_redis):
        """Test that different messages generate different cache keys."""
        cache = cache_service_with_mock_redis
        
        messages1 = [{"role": "user", "content": "Hello"}]
        messages2 = [{"role": "user", "content": "Hi"}]
        
        key1 = cache._generate_cache_key(messages1, "gpt-3.5-turbo", 0.7)
        key2 = cache._generate_cache_key(messages2, "gpt-3.5-turbo", 0.7)
        
        assert key1 != key2
    
    def test_cache_key_different_for_different_models(self, cache_service_with_mock_redis, sample_messages):
        """Test that different models generate different cache keys."""
        cache = cache_service_with_mock_redis
        
        key1 = cache._generate_cache_key(sample_messages, "gpt-3.5-turbo", 0.7)
        key2 = cache._generate_cache_key(sample_messages, "gpt-4", 0.7)
        
        assert key1 != key2
    
    def test_cache_key_different_for_different_temperature(self, cache_service_with_mock_redis, sample_messages):
        """Test that different temperatures generate different cache keys."""
        cache = cache_service_with_mock_redis
        
        key1 = cache._generate_cache_key(sample_messages, "gpt-3.5-turbo", 0.7)
        key2 = cache._generate_cache_key(sample_messages, "gpt-3.5-turbo", 0.9)
        
        assert key1 != key2
    
    def test_cache_get_miss(self, cache_service_with_mock_redis, mock_redis, sample_messages):
        """Test cache miss returns None."""
        cache = cache_service_with_mock_redis
        mock_redis.get.return_value = None
        
        result = cache.get(sample_messages, "gpt-3.5-turbo", 0.7)
        
        assert result is None
        assert mock_redis.get.called
    
    def test_cache_get_hit(self, cache_service_with_mock_redis, mock_redis, sample_messages, sample_cache_data):
        """Test cache hit returns cached data."""
        cache = cache_service_with_mock_redis
        mock_redis.get.return_value = json.dumps(sample_cache_data)
        
        result = cache.get(sample_messages, "gpt-3.5-turbo", 0.7)
        
        assert result is not None
        assert result["response"] == sample_cache_data["response"]
        assert result["tokens_used"] == sample_cache_data["tokens_used"]
        assert result["model"] == sample_cache_data["model"]
    
    def test_cache_set_success(self, cache_service_with_mock_redis, mock_redis, sample_messages):
        """Test successful cache set."""
        cache = cache_service_with_mock_redis
        
        success = cache.set(
            sample_messages,
            "gpt-3.5-turbo",
            0.7,
            "Test response",
            100,
            ttl=3600
        )
        
        assert success is True
        assert mock_redis.setex.called
        
        # Verify setex was called with correct parameters
        call_args = mock_redis.setex.call_args
        assert call_args[0][1] == 3600  # TTL
        
        # Verify the cached data structure
        cached_data = json.loads(call_args[0][2])
        assert cached_data["response"] == "Test response"
        assert cached_data["tokens_used"] == 100
        assert cached_data["model"] == "gpt-3.5-turbo"
    
    def test_cache_set_uses_default_ttl(self, cache_service_with_mock_redis, mock_redis, sample_messages):
        """Test cache set uses default TTL when not specified."""
        cache = cache_service_with_mock_redis
        
        with patch('app.cache.settings') as mock_settings:
            mock_settings.cache_ttl_seconds = 7200
            
            cache.set(sample_messages, "gpt-3.5-turbo", 0.7, "Test", 100)
            
            call_args = mock_redis.setex.call_args
            assert call_args[0][1] == 7200  # Should use default TTL
    
    def test_cache_disabled_when_redis_unavailable(self):
        """Test cache gracefully disables when Redis is unavailable."""
        with patch('app.cache.Redis') as mock_redis_class:
            mock_redis_class.from_url.side_effect = Exception("Connection failed")
            
            cache = CacheService()
            
            assert cache.enabled is False
            assert cache.redis_client is None
    
    def test_cache_get_when_disabled(self, sample_messages):
        """Test cache get returns None when caching is disabled."""
        cache = CacheService()
        cache.enabled = False
        
        result = cache.get(sample_messages, "gpt-3.5-turbo", 0.7)
        
        assert result is None
    
    def test_cache_set_when_disabled(self, sample_messages):
        """Test cache set returns False when caching is disabled."""
        cache = CacheService()
        cache.enabled = False
        
        success = cache.set(sample_messages, "gpt-3.5-turbo", 0.7, "Test", 100)
        
        assert success is False
    
    def test_cache_invalidate(self, cache_service_with_mock_redis, mock_redis):
        """Test cache invalidation."""
        cache = cache_service_with_mock_redis
        mock_redis.keys.return_value = ["key1", "key2", "key3"]
        mock_redis.delete.return_value = 3
        
        deleted = cache.invalidate("llm:cache:*")
        
        assert deleted == 3
        assert mock_redis.keys.called
        assert mock_redis.delete.called
    
    def test_cache_invalidate_no_keys(self, cache_service_with_mock_redis, mock_redis):
        """Test cache invalidation with no matching keys."""
        cache = cache_service_with_mock_redis
        mock_redis.keys.return_value = []
        
        deleted = cache.invalidate("llm:cache:*")
        
        assert deleted == 0
        assert not mock_redis.delete.called
    
    def test_cache_get_stats_enabled(self, cache_service_with_mock_redis, mock_redis):
        """Test getting cache stats when enabled."""
        cache = cache_service_with_mock_redis
        mock_redis.keys.return_value = ["key1", "key2"]
        
        stats = cache.get_stats()
        
        assert stats["enabled"] is True
        assert stats["total_cached_responses"] == 2
        assert "redis_info" in stats
        assert stats["redis_info"]["used_memory_human"] == "1.2M"
    
    def test_cache_get_stats_disabled(self):
        """Test getting cache stats when disabled."""
        cache = CacheService()
        cache.enabled = False
        
        stats = cache.get_stats()
        
        assert stats["enabled"] is False
        assert "total_cached_responses" not in stats
    
    def test_cache_get_handles_json_decode_error(self, cache_service_with_mock_redis, mock_redis, sample_messages):
        """Test cache get handles corrupted data gracefully."""
        cache = cache_service_with_mock_redis
        mock_redis.get.return_value = "invalid json{{"
        
        # Should not raise exception, should return None
        result = cache.get(sample_messages, "gpt-3.5-turbo", 0.7)
        
        assert result is None
    
    def test_cache_set_handles_redis_error(self, cache_service_with_mock_redis, mock_redis, sample_messages):
        """Test cache set handles Redis errors gracefully."""
        cache = cache_service_with_mock_redis
        mock_redis.setex.side_effect = Exception("Redis error")
        
        # Should not raise exception, should return False
        success = cache.set(sample_messages, "gpt-3.5-turbo", 0.7, "Test", 100)
        
        assert success is False
    
    def test_cache_invalidate_when_disabled(self):
        """Test cache invalidate returns 0 when disabled."""
        cache = CacheService()
        cache.enabled = False
        
        deleted = cache.invalidate()
        
        assert deleted == 0


class TestCacheServiceIntegration:
    """Integration tests for cache service with actual logic."""
    
    def test_full_cache_flow(self, cache_service_with_mock_redis, mock_redis, sample_messages):
        """Test complete cache flow: miss, set, hit."""
        cache = cache_service_with_mock_redis
        
        # First call - cache miss
        mock_redis.get.return_value = None
        result = cache.get(sample_messages, "gpt-3.5-turbo", 0.7)
        assert result is None
        
        # Set cache
        cache.set(sample_messages, "gpt-3.5-turbo", 0.7, "Cached response", 150)
        
        # Get the cached data from setex call
        cached_json = mock_redis.setex.call_args[0][2]
        
        # Second call - cache hit
        mock_redis.get.return_value = cached_json
        result = cache.get(sample_messages, "gpt-3.5-turbo", 0.7)
        
        assert result is not None
        assert result["response"] == "Cached response"
        assert result["tokens_used"] == 150
    
    def test_cache_key_determinism_with_message_order(self, cache_service_with_mock_redis):
        """Test that message order affects cache key."""
        cache = cache_service_with_mock_redis
        
        messages1 = [
            {"role": "user", "content": "A"},
            {"role": "assistant", "content": "B"}
        ]
        messages2 = [
            {"role": "assistant", "content": "B"},
            {"role": "user", "content": "A"}
        ]
        
        key1 = cache._generate_cache_key(messages1, "gpt-3.5-turbo", 0.7)
        key2 = cache._generate_cache_key(messages2, "gpt-3.5-turbo", 0.7)
        
        # Order matters, so keys should be different
        assert key1 != key2


"""Integration tests for caching with API endpoints."""

import pytest
from unittest.mock import patch, MagicMock, Mock
import json

from app.cache import cache_service


class TestCacheAPIIntegration:
    """Test caching integration with API endpoints."""
    
    @patch('app.services.llm_service.llm_service.client')
    @patch('app.cache.cache_service')
    def test_chat_endpoint_cache_miss(self, mock_cache, mock_openai_client, test_client, mock_openai_response):
        """Test chat endpoint with cache miss."""
        # Setup mocks
        mock_cache.get.return_value = None
        mock_cache.set.return_value = True
        mock_openai_client.chat.completions.create.return_value = mock_openai_response
        
        # Make request
        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "What is Python?",
                "user_id": "test_user"
            }
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert "cached" in data
        assert data["cached"] is False  # Should be cache miss
        assert mock_cache.get.called
        assert mock_openai_client.chat.completions.create.called
    
    @patch('app.services.llm_service.llm_service.client')
    @patch('app.cache.cache_service')
    def test_chat_endpoint_cache_hit(self, mock_cache, mock_openai_client, test_client):
        """Test chat endpoint with cache hit."""
        # Setup cache hit
        cached_response = {
            "response": "Python is a programming language.",
            "tokens_used": 100,
            "model": "gpt-3.5-turbo",
            "cached_at": 1234567890
        }
        mock_cache.get.return_value = cached_response
        
        # Make request
        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "What is Python?",
                "user_id": "test_user"
            }
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["cached"] is True  # Should be cache hit
        assert mock_cache.get.called
        # OpenAI should NOT be called on cache hit
        assert not mock_openai_client.chat.completions.create.called
    
    def test_cache_stats_endpoint(self, test_client):
        """Test cache stats endpoint."""
        with patch('app.cache.cache_service.get_stats') as mock_get_stats:
            mock_get_stats.return_value = {
                "enabled": True,
                "total_cached_responses": 42,
                "redis_info": {
                    "used_memory_human": "2.5M",
                    "connected_clients": 3
                }
            }
            
            response = test_client.get("/api/v1/cache/stats")
            
            assert response.status_code == 200
            data = response.json()
            assert data["enabled"] is True
            assert data["total_cached_responses"] == 42
            assert data["redis_info"]["used_memory_human"] == "2.5M"
    
    def test_cache_invalidate_endpoint(self, test_client):
        """Test cache invalidate endpoint."""
        with patch('app.cache.cache_service.invalidate') as mock_invalidate:
            mock_invalidate.return_value = 15
            
            response = test_client.post("/api/v1/cache/invalidate")
            
            assert response.status_code == 200
            data = response.json()
            assert data["deleted_entries"] == 15
            assert "message" in data
    
    @patch('app.services.llm_service.llm_service.client')
    @patch('app.config.settings')
    def test_cache_disabled_via_config(self, mock_settings, mock_openai_client, test_client, mock_openai_response):
        """Test that caching can be disabled via configuration."""
        mock_settings.cache_enabled = False
        mock_openai_client.chat.completions.create.return_value = mock_openai_response
        
        response = test_client.post(
            "/api/v1/chat",
            json={
                "message": "Test message",
                "user_id": "test_user"
            }
        )
        
        assert response.status_code == 200
        # Cache should not be used when disabled
        assert mock_openai_client.chat.completions.create.called


class TestCacheLLMServiceIntegration:
    """Test caching integration with LLM service."""
    
    @patch('app.services.llm_service.llm_service.client')
    def test_llm_service_uses_cache_on_hit(self, mock_client, cache_service_with_mock_redis, mock_redis, sample_messages):
        """Test LLM service returns cached response on cache hit."""
        from app.services.llm_service import llm_service
        
        # Setup cache hit
        cached_data = {
            "response": "Cached response",
            "tokens_used": 50,
            "model": "gpt-3.5-turbo",
            "cached_at": 1234567890
        }
        mock_redis.get.return_value = json.dumps(cached_data)
        
        with patch('app.services.llm_service.cache_service', cache_service_with_mock_redis):
            with patch('app.services.llm_service.settings') as mock_settings:
                mock_settings.cache_enabled = True
                
                # Call LLM service
                content, tokens, from_cache = llm_service.generate_response(sample_messages)
                
                # Should return cached data
                assert content == "Cached response"
                assert tokens == 50
                assert from_cache is True
                
                # OpenAI should NOT be called
                assert not mock_client.chat.completions.create.called
    
    @patch('app.services.llm_service.llm_service.client')
    def test_llm_service_calls_openai_on_miss(self, mock_client, cache_service_with_mock_redis, mock_redis, sample_messages, mock_openai_response):
        """Test LLM service calls OpenAI on cache miss."""
        from app.services.llm_service import llm_service
        
        # Setup cache miss
        mock_redis.get.return_value = None
        mock_client.chat.completions.create.return_value = mock_openai_response
        
        with patch('app.services.llm_service.cache_service', cache_service_with_mock_redis):
            with patch('app.services.llm_service.settings') as mock_settings:
                mock_settings.cache_enabled = True
                
                # Call LLM service
                content, tokens, from_cache = llm_service.generate_response(sample_messages)
                
                # Should call OpenAI
                assert from_cache is False
                assert mock_client.chat.completions.create.called
                
                # Should cache the response
                assert mock_redis.setex.called
    
    @patch('app.services.llm_service.llm_service.client')
    def test_llm_service_bypass_cache_parameter(self, mock_client, cache_service_with_mock_redis, mock_redis, sample_messages, mock_openai_response):
        """Test LLM service can bypass cache with use_cache=False."""
        from app.services.llm_service import llm_service
        
        mock_client.chat.completions.create.return_value = mock_openai_response
        
        with patch('app.services.llm_service.cache_service', cache_service_with_mock_redis):
            # Call with use_cache=False
            content, tokens, from_cache = llm_service.generate_response(
                sample_messages,
                use_cache=False
            )
            
            # Should not check cache
            assert not mock_redis.get.called
            
            # Should call OpenAI
            assert mock_client.chat.completions.create.called
            
            # Should not cache response
            assert not mock_redis.setex.called
            
            assert from_cache is False


class TestCachePerformance:
    """Performance-related cache tests."""
    
    def test_cache_key_generation_performance(self, cache_service_with_mock_redis, benchmark):
        """Test cache key generation performance."""
        cache = cache_service_with_mock_redis
        messages = [{"role": "user", "content": "Test " * 100}] * 10  # Large message
        
        # Benchmark should complete in reasonable time
        result = benchmark(cache._generate_cache_key, messages, "gpt-3.5-turbo", 0.7)
        
        assert result is not None
        assert result.startswith("llm:cache:")
    
    @pytest.mark.parametrize("message_count", [1, 5, 10, 20])
    def test_cache_with_varying_message_counts(self, cache_service_with_mock_redis, message_count):
        """Test caching with different conversation lengths."""
        cache = cache_service_with_mock_redis
        messages = [{"role": "user", "content": f"Message {i}"} for i in range(message_count)]
        
        # Should generate consistent keys regardless of message count
        key1 = cache._generate_cache_key(messages, "gpt-3.5-turbo", 0.7)
        key2 = cache._generate_cache_key(messages, "gpt-3.5-turbo", 0.7)
        
        assert key1 == key2
        assert len(key1) == 74  # Consistent length


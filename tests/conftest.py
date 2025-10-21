"""Pytest configuration and shared fixtures."""

import pytest
from unittest.mock import Mock, MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.cache import CacheService
from app.database import Database


@pytest.fixture
def test_client():
    """Create a test client for API testing."""
    return TestClient(app)


@pytest.fixture
def mock_redis():
    """Create a mock Redis client."""
    redis_mock = MagicMock()
    redis_mock.ping.return_value = True
    redis_mock.get.return_value = None
    redis_mock.setex.return_value = True
    redis_mock.delete.return_value = 0
    redis_mock.keys.return_value = []
    redis_mock.time.return_value = (1234567890, 0)
    redis_mock.info.return_value = {
        "used_memory_human": "1.2M",
        "connected_clients": 2
    }
    redis_mock.pipeline.return_value = redis_mock
    redis_mock.incr.return_value = 1
    redis_mock.expire.return_value = True
    redis_mock.execute.return_value = [1, True, 1, True]
    return redis_mock


@pytest.fixture
def cache_service_with_mock_redis(mock_redis, monkeypatch):
    """Create a CacheService with mocked Redis."""
    cache = CacheService()
    cache.redis_client = mock_redis
    cache.enabled = True
    return cache


@pytest.fixture
def sample_messages():
    """Sample conversation messages for testing."""
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is Python?"},
        {"role": "assistant", "content": "Python is a programming language."},
        {"role": "user", "content": "Tell me more."}
    ]


@pytest.fixture
def sample_cache_data():
    """Sample cached response data."""
    return {
        "response": "Python is a high-level programming language.",
        "tokens_used": 156,
        "model": "gpt-3.5-turbo",
        "cached_at": 1234567890
    }


@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response."""
    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message.content = "This is a test response from OpenAI."
    mock_response.usage.total_tokens = 100
    mock_response.usage.prompt_tokens = 50
    mock_response.usage.completion_tokens = 50
    return mock_response


@pytest.fixture
def mock_database_connection():
    """Mock database connection."""
    conn_mock = MagicMock()
    conn_mock.commit.return_value = None
    conn_mock.rollback.return_value = None
    return conn_mock


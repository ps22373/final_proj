import asyncio
import pytest

from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, MagicMock

from app.auth import redis as redis_module
from app.auth.redis import get_redis, add_to_blacklist, is_blacklisted

def run_async(async_func, *args, **kwargs):
    """Run an async function in a separate thread and event loop."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(
            lambda: asyncio.run(async_func(*args, **kwargs))
        )
        return future.result()


# Tests for get_redis()
def test_get_redis_creates_connection(monkeypatch):
    """Test that get_redis creates a Redis connection."""
    monkeypatch.delattr(get_redis, "redis", raising=False)

    fake_redis = MagicMock()
    mock_from_url = AsyncMock(return_value=fake_redis)

    monkeypatch.setattr(
        redis_module.aioredis,
        "from_url",
        mock_from_url,
    )

    result = run_async(get_redis)

    assert result is fake_redis
    mock_from_url.assert_awaited_once()


def test_get_redis_reuses_connection(monkeypatch):
    """Test that get_redis reuses its existing connection."""
    monkeypatch.delattr(get_redis, "redis", raising=False)

    fake_redis = MagicMock()
    mock_from_url = AsyncMock(return_value=fake_redis)

    monkeypatch.setattr(
        redis_module.aioredis,
        "from_url",
        mock_from_url,
    )

    first_result = run_async(get_redis)
    second_result = run_async(get_redis)

    assert first_result is second_result
    mock_from_url.assert_awaited_once()


# Tests for add_to_blacklist()
def test_add_to_blacklist(monkeypatch):
    """Test that a token is added to the Redis blacklist."""
    fake_redis = MagicMock()
    fake_redis.set = AsyncMock()

    monkeypatch.setattr(
        redis_module,
        "get_redis",
        AsyncMock(return_value=fake_redis),
    )

    run_async(add_to_blacklist, "test-jti", 3600)

    fake_redis.set.assert_awaited_once_with(
        "blacklist:test-jti",
        "1",
        ex=3600,
    )


# Tests for is_blacklisted()

def test_is_blacklisted_true(monkeypatch):
    """Test that is_blacklisted returns True when a token exists."""
    fake_redis = MagicMock()
    fake_redis.exists = AsyncMock(return_value=1)

    monkeypatch.setattr(
        redis_module,
        "get_redis",
        AsyncMock(return_value=fake_redis),
    )

    result = run_async(is_blacklisted, "test-jti")

    assert result == 1
    fake_redis.exists.assert_awaited_once_with("blacklist:test-jti")


def test_is_blacklisted_false(monkeypatch):
    """Test that is_blacklisted returns False when a token does not exist."""
    fake_redis = MagicMock()
    fake_redis.exists = AsyncMock(return_value=0)

    monkeypatch.setattr(
        redis_module,
        "get_redis",
        AsyncMock(return_value=fake_redis),
    )

    result = run_async(is_blacklisted, "test-jti")

    assert result == 0
    fake_redis.exists.assert_awaited_once_with("blacklist:test-jti")

"""
Simple rate limiter using Django cache backend.
"""
from django.core.cache import cache


def is_rate_limited(key: str, limit: int, window: int = 60) -> bool:
    """
    Check if a key has exceeded the rate limit.

    Args:
        key: Unique identifier for the rate limit bucket
        limit: Maximum number of requests allowed
        window: Time window in seconds

    Returns:
        True if rate limited, False otherwise
    """
    count = cache.get(key, 0)
    if count >= limit:
        return True
    # Use add() to set initial value with expiry, then incr()
    if count == 0:
        cache.add(key, 1, timeout=window)
    else:
        cache.incr(key)
    return False


def get_rate_limit_key(prefix: str, identifier: str) -> str:
    """Generate a cache key for rate limiting."""
    return f"ratelimit:{prefix}:{identifier}"

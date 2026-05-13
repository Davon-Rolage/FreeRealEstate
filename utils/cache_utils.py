"""
Cache utilities for FreeRealEstate.

Provides cache key generators and invalidation helpers for common
expensive operations across the platform.
"""

from django.core.cache import cache

# Cache TTL constants (in seconds)
CACHE_TTL_SHORT = 60          # 1 minute
CACHE_TTL_MEDIUM = 300        # 5 minutes
CACHE_TTL_LONG = 900          # 15 minutes
CACHE_TTL_HOUR = 3600         # 1 hour
CACHE_TTL_DAY = 86400         # 1 day
CACHE_TTL_MONTH = 2592000     # 30 days


def build_cache_key(prefix, *parts):
    """Build a colon-separated cache key from prefix and parts."""
    return ':'.join([prefix] + [str(p) for p in parts if p is not None])


# ---------------------------------------------------------------------------
# Home / Dashboard cache keys
# ---------------------------------------------------------------------------

def home_stats_cache_key():
    return build_cache_key('home', 'stats')


def home_featured_cache_key():
    return build_cache_key('home', 'featured')


# ---------------------------------------------------------------------------
# Listing cache keys
# ---------------------------------------------------------------------------

def listing_detail_cache_key(listing_id):
    return build_cache_key('listing', 'detail', listing_id)


def listing_list_cache_key(query_hash=None):
    return build_cache_key('listing', 'list', query_hash or 'default')


def listing_filters_cache_key():
    return build_cache_key('listing', 'filters')


# ---------------------------------------------------------------------------
# Agent cache keys
# ---------------------------------------------------------------------------

def agent_list_cache_key(query_hash=None):
    return build_cache_key('agent', 'list', query_hash or 'default')


def agent_detail_cache_key(agent_id):
    return build_cache_key('agent', 'detail', agent_id)


def agent_stats_cache_key(agent_id):
    return build_cache_key('agent', 'stats', agent_id)


# ---------------------------------------------------------------------------
# Search / Metadata cache keys
# ---------------------------------------------------------------------------

def search_suggestions_cache_key():
    return build_cache_key('search', 'suggestions')


def property_types_cache_key():
    return build_cache_key('metadata', 'property_types')


def availabilities_cache_key():
    return build_cache_key('metadata', 'availabilities')


def geocode_cache_key(address_hash):
    return build_cache_key('geocode', address_hash)


# ---------------------------------------------------------------------------
# Invalidation helpers
# ---------------------------------------------------------------------------

def invalidate_home_cache():
    """Invalidate all home page related caches."""
    cache.delete(home_stats_cache_key())
    cache.delete(home_featured_cache_key())


def invalidate_listing_cache(listing_id=None):
    """Invalidate listing caches. If listing_id provided, invalidate detail only."""
    if listing_id:
        cache.delete(listing_detail_cache_key(listing_id))
    else:
        # Delete all listing list caches using pattern is not supported
        # by all backends, so we rely on TTL expiry for list caches.
        pass
    # Always invalidate home since listings appear there
    invalidate_home_cache()
    # Invalidate filter options
    cache.delete(listing_filters_cache_key())


def invalidate_agent_cache(agent_id=None):
    """Invalidate agent caches."""
    if agent_id:
        cache.delete(agent_detail_cache_key(agent_id))
        cache.delete(agent_stats_cache_key(agent_id))
    # Agent list uses TTL expiry for simplicity


def invalidate_metadata_cache():
    """Invalidate property types and availabilities cache."""
    cache.delete(property_types_cache_key())
    cache.delete(availabilities_cache_key())

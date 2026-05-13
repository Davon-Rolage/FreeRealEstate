"""
Cache invalidation signals for core models.

When listings, property types, or availabilities change, we invalidate
the relevant Redis cache keys to ensure stale data is never served.
"""

from django.db.models.signals import post_save, post_delete, m2m_changed
from django.dispatch import receiver
from django.core.cache import cache

from utils.cache_utils import (
    invalidate_home_cache,
    invalidate_listing_cache,
    invalidate_metadata_cache,
    listing_filters_cache_key,
    home_featured_cache_key,
)

from apps.listings.models import Listing, ListingImage, PropertyType, Availability


# ---------------------------------------------------------------------------
# Listing cache invalidation
# ---------------------------------------------------------------------------

@receiver(post_save, sender=Listing)
def invalidate_listing_on_save(sender, instance, created, **kwargs):
    """Invalidate caches when a listing is created or updated."""
    invalidate_listing_cache(instance.id)
    # Also invalidate the featured listings cache
    cache.delete(home_featured_cache_key())


@receiver(post_delete, sender=Listing)
def invalidate_listing_on_delete(sender, instance, **kwargs):
    """Invalidate caches when a listing is deleted."""
    invalidate_listing_cache(instance.id)
    cache.delete(home_featured_cache_key())


# ---------------------------------------------------------------------------
# ListingImage cache invalidation
# ---------------------------------------------------------------------------

@receiver(post_save, sender=ListingImage)
def invalidate_listing_image_on_save(sender, instance, created, **kwargs):
    """Invalidate listing detail cache when an image changes."""
    if instance.listing_id:
        invalidate_listing_cache(instance.listing_id)


@receiver(post_delete, sender=ListingImage)
def invalidate_listing_image_on_delete(sender, instance, **kwargs):
    """Invalidate listing detail cache when an image is deleted."""
    if instance.listing_id:
        invalidate_listing_cache(instance.listing_id)


# ---------------------------------------------------------------------------
# Metadata cache invalidation
# ---------------------------------------------------------------------------

@receiver(post_save, sender=PropertyType)
def invalidate_property_types_on_save(sender, instance, created, **kwargs):
    """Invalidate property type caches when modified."""
    invalidate_metadata_cache()
    cache.delete(listing_filters_cache_key())


@receiver(post_delete, sender=PropertyType)
def invalidate_property_types_on_delete(sender, instance, **kwargs):
    """Invalidate property type caches when deleted."""
    invalidate_metadata_cache()
    cache.delete(listing_filters_cache_key())


@receiver(post_save, sender=Availability)
def invalidate_availabilities_on_save(sender, instance, created, **kwargs):
    """Invalidate availability caches when modified."""
    invalidate_metadata_cache()
    cache.delete(listing_filters_cache_key())


@receiver(post_delete, sender=Availability)
def invalidate_availabilities_on_delete(sender, instance, **kwargs):
    """Invalidate availability caches when deleted."""
    invalidate_metadata_cache()
    cache.delete(listing_filters_cache_key())

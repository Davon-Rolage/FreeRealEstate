from django.db.models import Q, Count, Sum
from django.core.cache import cache
from .models import Thread


def unread_messages_count(request):
    """
    Add unread messages count to context for authenticated users.
    Uses Redis cache with 30-second TTL to reduce DB load.
    """
    if not request.user.is_authenticated:
        return {'unread_messages_count': 0}

    cache_key = f'unread_count:{request.user.id}'
    unread_count = cache.get(cache_key)

    if unread_count is None:
        unread_count = Thread.objects.filter(
            Q(sender=request.user) | Q(recipient=request.user),
            is_active=True
        ).exclude(
            Q(sender=request.user, deleted_by_sender=True) |
            Q(recipient=request.user, deleted_by_recipient=True)
        ).annotate(
            unread_count=Count(
                'messages',
                filter=Q(messages__is_read=False) & ~Q(messages__sender=request.user)
            )
        ).aggregate(total=Sum('unread_count'))['total'] or 0
        cache.set(cache_key, unread_count, timeout=30)

    return {'unread_messages_count': unread_count}

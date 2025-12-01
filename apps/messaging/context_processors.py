from django.db.models import Q, Count, Sum
from .models import Thread

def unread_messages_count(request):
    """
    Add unread messages count to context for authenticated users
    """
    if request.user.is_authenticated:
        unread_count = Thread.objects.filter(
            Q(sender=request.user) | Q(recipient=request.user),
            is_active=True
        ).annotate(
            unread_count=Count('messages', filter=Q(messages__is_read=False) & ~Q(messages__sender=request.user))
        ).aggregate(total=Sum('unread_count'))['total'] or 0
        
        return {
            'unread_messages_count': unread_count
        }
    
    return {'unread_messages_count': 0}

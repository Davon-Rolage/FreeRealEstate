from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Count
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils import timezone
from datetime import timedelta
import json

from .models import Notification, EmailNotification
from apps.core.models import Listing
from apps.accounts.models import User


class NotificationListView(LoginRequiredMixin, ListView):
    """List user notifications"""
    model = Notification
    template_name = 'apps/notifications/notifications.html'
    context_object_name = 'notifications'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Notification.objects.filter(
            user=self.request.user
        ).select_related('sender').order_by('-created_at')
        
        # Filter by type
        notification_type = self.request.GET.get('type')
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)
        
        # Filter by read status
        is_read = self.request.GET.get('read')
        if is_read == 'true':
            queryset = queryset.filter(is_read=True)
        elif is_read == 'false':
            queryset = queryset.filter(is_read=False)
        
        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(message__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get notification counts
        context.update({
            'unread_count': Notification.objects.filter(user=user, is_read=False).count(),
            'total_count': Notification.objects.filter(user=user).count(),
            'recent_count': Notification.objects.filter(
                user=user,
                created_at__gte=timezone.now() - timedelta(days=7)
            ).count(),
        })
        
        # Get notification types
        context['notification_types'] = Notification.objects.filter(
            user=user
        ).values('notification_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        return context


class NotificationDetailView(LoginRequiredMixin, DetailView):
    """Detail view for a notification"""
    model = Notification
    template_name = 'apps/notifications/notification_detail.html'
    context_object_name = 'notification'
    
    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).select_related('sender')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        notification = self.get_object()
        
        # Mark as read
        if not notification.is_read:
            notification.is_read = True
            notification.read_at = timezone.now()
            notification.save()
        
        return context


class NotificationSettingsView(LoginRequiredMixin, TemplateView):
    """Notification settings page"""
    template_name = 'apps/notifications/settings.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get user's notification preferences
        user_profile = getattr(user, 'userprofile', None)
        
        context.update({
            'email_notifications': user_profile.email_notifications if user_profile else True,
            'property_alerts': user_profile.property_alerts if user_profile else True,
            'message_notifications': user_profile.message_notifications if user_profile else True,
            'review_notifications': user_profile.review_notifications if user_profile else True,
            'price_alerts': user_profile.price_alerts if user_profile else True,
        })
        
        return context


# AJAX Views
@login_required
@require_POST
def mark_notification_read(request, notification_id):
    """Mark a notification as read"""
    try:
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save()
        
        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()
        
        return JsonResponse({
            'success': True,
            'unread_count': unread_count,
            'message': 'Notification marked as read'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def mark_all_read(request):
    """Mark all notifications as read"""
    try:
        Notification.objects.filter(
            user=request.user,
            is_read=False
        ).update(is_read=True, read_at=timezone.now())
        
        return JsonResponse({
            'success': True,
            'message': 'All notifications marked as read'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def delete_notification(request, notification_id):
    """Delete a notification"""
    try:
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        notification.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Notification deleted successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def delete_all_read(request):
    """Delete all read notifications"""
    try:
        deleted_count, _ = Notification.objects.filter(
            user=request.user,
            is_read=True
        ).delete()
        
        return JsonResponse({
            'success': True,
            'deleted_count': deleted_count,
            'message': f'{deleted_count} notifications deleted successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
@require_POST
def update_notification_settings(request):
    """Update notification preferences"""
    try:
        data = json.loads(request.body)
        user_profile = getattr(request.user, 'userprofile', None)
        
        if not user_profile:
            from apps.accounts.models import UserProfile
            user_profile = UserProfile.objects.create(user=request.user)
        
        # Update settings
        user_profile.email_notifications = data.get('email_notifications', True)
        user_profile.property_alerts = data.get('property_alerts', True)
        user_profile.message_notifications = data.get('message_notifications', True)
        user_profile.review_notifications = data.get('review_notifications', True)
        user_profile.price_alerts = data.get('price_alerts', True)
        
        user_profile.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Notification settings updated successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


@login_required
def get_unread_count(request):
    """Get unread notification count"""
    count = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()
    
    return JsonResponse({
        'success': True,
        'unread_count': count
    })


@login_required
def get_recent_notifications(request):
    """Get recent notifications for dropdown"""
    notifications = Notification.objects.filter(
        user=request.user
    ).select_related('sender').order_by('-created_at')[:5]
    
    notification_data = []
    for notification in notifications:
        notification_data.append({
            'id': notification.id,
            'title': notification.title,
            'message': notification.message,
            'type': notification.notification_type,
            'is_read': notification.is_read,
            'created_at': notification.created_at.isoformat(),
            'sender_name': notification.sender.get_full_name() if notification.sender else None,
            'action_url': notification.action_url,
        })
    
    return JsonResponse({
        'success': True,
        'notifications': notification_data
    })


@login_required
@require_POST
def create_notification(request):
    """Create a new notification (for testing/admin use)"""
    try:
        data = json.loads(request.body)
        
        notification = Notification.objects.create(
            user=request.user,
            title=data.get('title', 'Test Notification'),
            message=data.get('message', 'This is a test notification'),
            notification_type=data.get('type', 'info'),
            action_url=data.get('action_url'),
            sender=request.user
        )
        
        return JsonResponse({
            'success': True,
            'notification_id': notification.id,
            'message': 'Notification created successfully'
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        }, status=400)


def index(request):
    """Legacy index view - redirect to notifications list"""
    return NotificationListView.as_view()(request)

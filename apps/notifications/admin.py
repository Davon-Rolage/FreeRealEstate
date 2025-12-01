from django.contrib import admin
from django.utils.html import format_html
from .models import Notification, EmailNotification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'notification_type', 'title', 'is_read', 
        'created_at', 'read_at'
    ]
    list_filter = [
        'notification_type', 'is_read', 'created_at', 'read_at'
    ]
    search_fields = [
        'user__email', 'user__username', 'title', 'message'
    ]
    list_editable = ['is_read']
    readonly_fields = ['created_at', 'read_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'sender')


@admin.register(EmailNotification)
class EmailNotificationAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'subject', 'is_sent', 'sent_at'
    ]
    list_filter = [
        'is_sent', 'sent_at'
    ]
    search_fields = [
        'user__email', 'subject', 'body'
    ]
    list_editable = ['is_sent']
    readonly_fields = ['sent_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')

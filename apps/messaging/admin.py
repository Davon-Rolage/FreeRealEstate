from django.contrib import admin
from .models import Thread, Message


@admin.register(Thread)
class ThreadAdmin(admin.ModelAdmin):
    list_display = ['id', 'sender', 'recipient', 'subject', 'created_at', 'updated_at', 'is_active']
    list_filter = ['created_at', 'updated_at', 'is_active']
    search_fields = ['sender__username', 'recipient__username', 'subject']
    readonly_fields = ['created_at', 'updated_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('sender', 'recipient')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'thread', 'sender', 'content_preview', 'created_at', 'is_read']
    list_filter = ['created_at', 'is_read']
    search_fields = ['sender__username', 'content']
    readonly_fields = ['created_at']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('thread', 'sender')

from django.contrib import admin
from django.utils.html import format_html
from .models import SavedSearch, SearchHistory


@admin.register(SavedSearch)
class SavedSearchAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'name', 'email_alerts', 'created_at'
    ]
    list_filter = [
        'email_alerts', 'created_at'
    ]
    search_fields = [
        'user__email', 'user__username', 'name'
    ]
    list_editable = ['email_alerts']
    readonly_fields = ['created_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(SearchHistory)
class SearchHistoryAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'ip_address', 'created_at'
    ]
    list_filter = ['created_at']
    search_fields = [
        'user__email', 'user__username', 'ip_address'
    ]
    readonly_fields = ['created_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')
    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False

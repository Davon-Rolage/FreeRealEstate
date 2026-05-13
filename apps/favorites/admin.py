from django.contrib import admin
from django.utils.html import format_html
from .models import Favorite


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'listing', 'created_at', 'updated_at', 'has_notes'
    ]
    list_filter = ['created_at', 'updated_at', 'price_changed', 'alert_settings']
    search_fields = [
        'user__email', 'user__username', 'listing__title',
        'listing__address', 'notes'
    ]
    readonly_fields = ['created_at', 'updated_at']
    
    def has_notes(self, obj):
        return format_html('<span class="{}">{}</span>',
                          'text-success' if obj.notes else 'text-danger',
                          'Yes' if obj.notes else 'No')
    has_notes.short_description = 'Has Notes'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'listing')

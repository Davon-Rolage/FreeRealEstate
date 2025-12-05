from django.contrib import admin
from django.utils.html import format_html
from .models import AgentReview


@admin.register(AgentReview)
class AgentReviewAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'agent', 'rating_stars', 'transaction_type',
        'created_at'
    ]
    list_filter = [
        'rating', 'transaction_type', 'created_at'
    ]
    search_fields = [
        'user__email', 'user__username', 'agent__user__first_name',
        'agent__user__last_name', 'comment'
    ]
    readonly_fields = ['created_at']
    
    def rating_stars(self, obj):
        return format_html('<span style="color: gold;">{} ⭐</span>', obj.rating)
    rating_stars.short_description = 'Rating'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'agent__user')

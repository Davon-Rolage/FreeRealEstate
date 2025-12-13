from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Avg, Count
from .models import Agency, AgentProfile


class AgentProfileInline(admin.TabularInline):
    model = AgentProfile
    extra = 1
    fields = ['user', 'license_number', 'specialties', 'years_of_experience', 'is_verified']


@admin.register(Agency)
class AgencyAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'website', 'phone', 'address', 
        'agent_count', 'is_active'
    ]
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description', 'email']
    list_editable = ['is_active']
    inlines = [AgentProfileInline]
    readonly_fields = ['created_at']
    
    def agent_count(self, obj):
        count = obj.agentprofile_set.count()
        return format_html('<span style="color: blue;">{}</span>', count)
    agent_count.short_description = 'Agents'


@admin.register(AgentProfile)
class AgentProfileAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'agency', 'license_number', 'specialties', 
        'years_of_experience', 'is_verified'
    ]
    list_filter = [
        'is_verified', 'agency', 
        'years_of_experience'
    ]
    search_fields = [
        'user__first_name', 'user__last_name', 'user__email', 
        'license_number', 'agency__name'
    ]
    list_editable = ['is_verified']
    readonly_fields = ['created_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'agency', 'license_number', 'specialties')
        }),
        ('Experience', {
            'fields': ('years_of_experience', 'bio', 'languages')
        }),
        ('Contact', {
            'fields': ('phone', 'social_links')
        }),
        ('Status', {
            'fields': ('is_verified',)
        }),
        ('Metadata', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user', 'agency')

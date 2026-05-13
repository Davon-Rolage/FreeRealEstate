from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Avg, Count
from .models import Agency, AgentProfile, AgentVerificationRequest, VerificationDocument, VerificationRequestHistory


class AgentProfileInline(admin.TabularInline):
    model = AgentProfile
    extra = 1
    fields = ['user', 'license_number', 'specialties', 'is_verified']


class VerificationDocumentInline(admin.TabularInline):
    model = VerificationDocument
    extra = 0
    readonly_fields = ['filename', 'file_type', 'uploaded_at', 'file_link']
    fields = ['filename', 'file_type', 'uploaded_at', 'file_link']

    def file_link(self, obj):
        if obj.file:
            return format_html('<a href="{}" target="_blank">View File</a>', obj.file.url)
        return '-'
    file_link.short_description = 'File'


class VerificationRequestHistoryInline(admin.TabularInline):
    model = VerificationRequestHistory
    extra = 0
    readonly_fields = ['old_status', 'new_status', 'changed_by', 'timestamp', 'notes']
    fields = ['timestamp', 'old_status', 'new_status', 'changed_by', 'notes']
    ordering = ['-timestamp']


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
        count = obj.agent_profiles.count()
        return format_html('<span class="text-primary">{}</span>', count)
    agent_count.short_description = 'Agents'


@admin.register(AgentProfile)
class AgentProfileAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'agency', 'license_number', 'specialties', 
        'is_verified'
    ]
    list_filter = [
        'is_verified', 'agency'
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
            'fields': ('bio', 'languages')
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


@admin.register(AgentVerificationRequest)
class AgentVerificationRequestAdmin(admin.ModelAdmin):
    list_display = [
        'agent_profile', 'status', 'submitted_at', 'reviewed_at', 'reviewed_by'
    ]
    list_filter = ['status', 'submitted_at', 'reviewed_at']
    search_fields = [
        'agent_profile__user__first_name',
        'agent_profile__user__last_name',
        'agent_profile__user__email',
        'agent_profile__user__username'
    ]
    readonly_fields = ['submitted_at', 'reviewed_at', 'resubmitted_at', 'cancelled_at']
    inlines = [VerificationDocumentInline, VerificationRequestHistoryInline]
    fieldsets = (
        ('Request Information', {
            'fields': ('agent_profile', 'status', 'notes')
        }),
        ('Review', {
            'fields': ('reviewed_at', 'reviewed_by', 'rejection_reason')
        }),
        ('Resubmission', {
            'fields': ('resubmitted_at',)
        }),
        ('Cancellation', {
            'fields': ('cancelled_at', 'cancelled_by')
        }),
        ('Submission', {
            'fields': ('submitted_at',)
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'agent_profile__user', 'reviewed_by', 'cancelled_by'
        )

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from .models import User, Profile, UserProfile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Unified Profile'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('profile_picture', 'bio', 'phone', 'location', 'website', 'social_links')
        }),
        ('Agent Information (if applicable)', {
            'fields': ('license_number', 'agency', 'years_of_experience', 'specialties', 
                      'languages', 'service_areas', 'commission_rate'),
            'classes': ('collapse',)
        }),
        ('Verification & Performance', {
            'fields': ('is_verified_agent', 'verification_documents', 'average_rating', 'total_sales'),
            'classes': ('collapse',)
        }),
        ('Preferences', {
            'fields': ('preferred_language', 'email_notifications', 'push_notifications', 'saved_searches')
        }),
    )


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Legacy Profile'
    fields = ['preferred_language', 'email_notifications', 'push_notifications', 'saved_searches']


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = [
        'email', 'username', 'first_name', 'last_name', 
        'is_agent', 'is_verified', 'is_staff', 'is_active', 'date_joined'
    ]
    list_filter = [
        'is_agent', 'is_verified', 'is_staff', 'is_active', 
        'date_joined', 'last_login'
    ]
    search_fields = ['email', 'username', 'first_name', 'last_name']
    ordering = ['-date_joined']
    inlines = [ProfileInline]  # Use unified profile instead of legacy
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {'fields': ('first_name', 'last_name', 'email', 'phone_number', 'date_of_birth')}),
        (_('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'is_agent', 'is_verified', 'groups', 'user_permissions'),
        }),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'display_name', 'is_agent_profile', 'is_verified_agent', 
        'phone', 'location', 'average_rating', 'created_at'
    ]
    list_filter = [
        'user__is_agent', 'is_verified_agent', 'preferred_language', 
        'email_notifications', 'created_at'
    ]
    search_fields = [
        'user__email', 'user__username', 'user__first_name', 'user__last_name',
        'bio', 'location', 'specialties'
    ]
    ordering = ['-created_at']
    
    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Basic Profile', {
            'fields': ('profile_picture', 'bio', 'phone', 'location', 'website', 'social_links')
        }),
        ('Agent Information', {
            'fields': ('license_number', 'agency', 'years_of_experience', 'specialties', 
                      'languages', 'service_areas', 'commission_rate'),
            'classes': ('collapse',),
            'description': 'Only applicable for users with is_agent=True'
        }),
        ('Verification & Performance', {
            'fields': ('is_verified_agent', 'verification_documents', 'average_rating', 'total_sales'),
            'classes': ('collapse',)
        }),
        ('Preferences', {
            'fields': ('preferred_language', 'email_notifications', 'push_notifications', 'saved_searches')
        }),
    )
    
    def display_name(self, obj):
        return obj.display_name
    display_name.short_description = 'Display Name'
    
    def is_agent_profile(self, obj):
        return obj.user.is_agent
    is_agent_profile.boolean = True
    is_agent_profile.short_description = 'Is Agent'


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'preferred_language', 'email_notifications', 
        'push_notifications', 'saved_searches_count'
    ]
    list_filter = [
        'preferred_language', 'email_notifications', 'push_notifications'
    ]
    search_fields = ['user__email', 'user__username', 'user__first_name', 'user__last_name']
    
    def saved_searches_count(self, obj):
        count = len(obj.saved_searches) if obj.saved_searches else 0
        return format_html('<span style="color: blue;">{}</span>', count)
    saved_searches_count.short_description = 'Saved Searches'

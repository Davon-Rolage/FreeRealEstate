from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'

    fieldsets = (
        ('Basic Information', {
            'fields': ('profile_picture', 'bio', 'phone', 'location', 'website', 'social_links')
        }),
        ('Preferences', {
            'fields': ('preferred_language', 'email_notifications', 'push_notifications', 'message_popup_notifications', 'saved_searches')
        }),
    )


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
    inlines = [ProfileInline]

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
        'user', 'display_name', 'is_agent_profile',
        'phone', 'location', 'preferred_language', 'created_at'
    ]
    list_filter = [
        'user__is_agent', 'preferred_language',
        'email_notifications', 'created_at'
    ]
    search_fields = [
        'user__email', 'user__username', 'user__first_name', 'user__last_name',
        'bio', 'location'
    ]
    ordering = ['-created_at']

    fieldsets = (
        ('User Information', {
            'fields': ('user',)
        }),
        ('Basic Profile', {
            'fields': ('profile_picture', 'bio', 'phone', 'location', 'website', 'social_links')
        }),
        ('Preferences', {
            'fields': ('preferred_language', 'email_notifications', 'push_notifications', 'message_popup_notifications', 'saved_searches')
        }),
    )

    def display_name(self, obj):
        return obj.display_name
    display_name.short_description = 'Display Name'

    def is_agent_profile(self, obj):
        return obj.user.is_agent
    is_agent_profile.boolean = True
    is_agent_profile.short_description = 'Is Agent'

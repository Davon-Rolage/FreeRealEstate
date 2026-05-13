from django.urls import path
from django.views.generic import TemplateView, RedirectView

from . import views

app_name = 'accounts'

urlpatterns = [
    # Backward-compatibility redirects (old manual URLs → allauth URLs)
    path('register/', RedirectView.as_view(url='/accounts/signup/', permanent=False), name='register'),
    path('password-reset/', RedirectView.as_view(url='/accounts/password/reset/', permanent=False), name='password_reset'),
    path('password-reset/done/', RedirectView.as_view(url='/accounts/password/reset/done/', permanent=False), name='password_reset_done'),
    path('reset/done/', RedirectView.as_view(url='/accounts/password/reset/key/done/', permanent=False), name='password_reset_complete'),

    # Profile
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileUpdateView.as_view(), name='profile_edit'),
    path('profile/<str:username>/', views.ProfileView.as_view(), name='user_profile'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),

    # AJAX endpoints
    path('update-notifications/', views.update_notification_settings, name='update_notifications'),
    path('delete-account/', views.delete_account, name='delete_account'),

    # Profile actions
    path('change-photo/', views.change_profile_photo, name='change_photo'),
    path('remove-photo/', views.remove_profile_photo, name='remove_photo'),
    path('deactivate/', views.deactivate_account, name='deactivate'),
    path('delete/', views.delete_account, name='delete'),
    path('block-user/<int:user_id>/', views.block_user, name='block_user'),
    path('check-block-status/<int:user_id>/', views.check_block_status, name='check_block_status'),

    # API endpoints for mobile app
    path('api/login/', views.api_login, name='api_login'),
    path('api/logout/', views.api_logout, name='api_logout'),
    path('api/register/', views.api_register, name='api_register'),
    path('api/profile/', views.api_profile, name='api_profile'),
    path('api/stats/', views.api_user_stats, name='api_user_stats'),
    path('api/social/google/', views.api_google_login, name='api_google_login'),

    # Help
    path('help/', TemplateView.as_view(template_name='apps/accounts/help.html'), name='help'),

    # Impersonation (superuser only) - using django-hijack
    path('reincarnate/', views.ImpersonateUserSelectView.as_view(), name='impersonate_select'),
]

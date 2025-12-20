from django.urls import path
from django.views.generic import TemplateView

from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('register/', views.SignUpView.as_view(), name='register'),
    path('activate/<uidb64>/<token>/', views.ActivateAccountView.as_view(), name='activate'),
    
    # Password Reset
    path('password-reset/', views.CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', 
         TemplateView.as_view(template_name='apps/accounts/password_reset_done.html'), 
         name='password_reset_done'),
    path('reset/<uidb64>/<token>/', views.CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', 
         TemplateView.as_view(template_name='apps/accounts/password_reset_complete.html'), 
         name='password_reset_complete'),
    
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
    path('change-password/', views.change_password, name='change_password'),
    path('deactivate/', views.deactivate_account, name='deactivate'),
    path('delete/', views.delete_account, name='delete'),
    path('block-user/<int:user_id>/', views.block_user, name='block_user'),
    path('check-block-status/<int:user_id>/', views.check_block_status, name='check_block_status'),
    
    # API endpoints for mobile app
    path('api/login/', views.api_login, name='api_login'),
    path('api/logout/', views.api_logout, name='api_logout'),
    path('api/profile/', views.api_profile, name='api_profile'),
    path('api/stats/', views.api_user_stats, name='api_user_stats'),
    
    # Help
    path('help/', TemplateView.as_view(template_name='apps/accounts/help.html'), name='help'),
    
    # Impersonation (superuser only) - using django-hijack
    path('reincarnate/', views.ImpersonateUserSelectView.as_view(), name='impersonate_select'),
]

from django.urls import path

from . import views
from . import views_verification

app_name = 'agents'

urlpatterns = [
    # Agent listings and profiles
    path('', views.AgentListView.as_view(), name='list'),
    path('agent/<str:username>/', views.AgentDetailView.as_view(), name='detail'),
    path('profile/create/', views.AgentCreateView.as_view(), name='profile_create'),
    path('profile/verify/', views_verification.submit_verification_request, name='submit_verification'),
    
    # Verification management (moderators only)
    path('verification/', views_verification.VerificationRequestListView.as_view(), name='verification_list'),
    path('verification/<int:pk>/', views_verification.VerificationRequestDetailView.as_view(), name='verification_detail'),
    path('verification/resubmit/', views_verification.resubmit_verification_request, name='verification_resubmit'),
    path('verification/cancel/<int:pk>/', views_verification.cancel_verification_request, name='verification_cancel'),
    
    # AJAX endpoints
    path('contact/<int:agent_id>/', views.contact_agent, name='contact_agent_from_list'),
    path('rate/<int:agent_id>/', views.rate_agent, name='rate'),
    
    # API endpoints
    path('api/agents/', views.api_agents, name='api_agents'),
    path('api/agents/<int:agent_id>/', views.api_agent_detail, name='api_agent_detail'),
    path('api/dashboard/', views.api_agent_dashboard, name='api_agent_dashboard'),
]

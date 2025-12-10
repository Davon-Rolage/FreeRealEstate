from django.urls import path
from . import views

app_name = 'agents'

urlpatterns = [
    # Agent listings and profiles
    path('', views.AgentListView.as_view(), name='list'),
    path('agent/<str:username>/', views.AgentDetailView.as_view(), name='detail'),
    path('profile/create/', views.AgentCreateView.as_view(), name='profile_create'),
    path('profile/<str:username>/edit/', views.AgentUpdateView.as_view(), name='profile_edit'),
    path('dashboard/', views.AgentDashboardView.as_view(), name='dashboard'),
    
    # Agencies
    path('agencies/', views.AgencyListView.as_view(), name='agencies'),
    path('agency/<int:pk>/', views.AgencyDetailView.as_view(), name='agency_detail'),
    
    # AJAX endpoints
    path('contact/<int:agent_id>/', views.contact_agent, name='contact_agent_from_list'),
    path('rate/<int:agent_id>/', views.rate_agent, name='rate'),
    
    # Legacy
    path('index/', views.index, name='index'),
]

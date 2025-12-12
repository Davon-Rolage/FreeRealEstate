from django.urls import path
from . import views

app_name = 'agents'

urlpatterns = [
    # Agent listings and profiles
    path('', views.AgentListView.as_view(), name='list'),
    path('agent/<str:username>/', views.AgentDetailView.as_view(), name='detail'),
    path('profile/create/', views.AgentCreateView.as_view(), name='profile_create'),
    path('dashboard/', views.AgentDashboardView.as_view(), name='dashboard'),
    
    # AJAX endpoints
    path('contact/<int:agent_id>/', views.contact_agent, name='contact_agent_from_list'),
    path('rate/<int:agent_id>/', views.rate_agent, name='rate'),
]

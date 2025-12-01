from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    # Main inbox and thread views
    path('', views.InboxView.as_view(), name='inbox'),
    path('thread/<int:pk>/', views.ThreadView.as_view(), name='thread'),
    path('compose/', views.ComposeView.as_view(), name='compose'),
    
    # Actions
    path('send/<int:thread_id>/', views.send_message, name='send_message'),
    path('delete/<int:thread_id>/', views.delete_thread, name='delete_thread'),
    path('mark-read/<int:thread_id>/', views.mark_thread_read, name='mark_read'),
    
    # Search and utilities
    path('search-users/', views.search_users, name='search_users'),
    path('contact-agent/<int:listing_id>/', views.contact_agent, name='contact_agent'),
]

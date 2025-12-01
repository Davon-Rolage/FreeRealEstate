from django.urls import path
from . import views

app_name = 'notifications'

urlpatterns = [
    # Notifications
    path('', views.NotificationListView.as_view(), name='list'),
    path('notification/<int:pk>/', views.NotificationDetailView.as_view(), name='detail'),
    path('settings/', views.NotificationSettingsView.as_view(), name='settings'),
    
    # AJAX endpoints
    path('mark-read/<int:notification_id>/', views.mark_notification_read, name='mark_read'),
    path('mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('delete/<int:notification_id>/', views.delete_notification, name='delete'),
    path('delete-all-read/', views.delete_all_read, name='delete_all_read'),
    path('update-settings/', views.update_notification_settings, name='update_settings'),
    path('unread-count/', views.get_unread_count, name='unread_count'),
    path('recent/', views.get_recent_notifications, name='recent'),
    path('create/', views.create_notification, name='create'),
    
    # Legacy
    path('index/', views.index, name='index'),
]

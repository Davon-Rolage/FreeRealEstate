from django.urls import path
from . import views

app_name = 'search'

urlpatterns = [
    # Search
    path('', views.SearchView.as_view(), name='search'),
    
    # Saved searches
    path('saved/', views.SavedSearchListView.as_view(), name='saved_searches'),
    path('saved/create/', views.SavedSearchCreateView.as_view(), name='save_search'),
    path('saved/<int:pk>/edit/', views.SavedSearchUpdateView.as_view(), name='edit_search'),
    path('saved/<int:pk>/delete/', views.SavedSearchDeleteView.as_view(), name='delete_search'),
    
    # Search history
    path('history/', views.SearchHistoryView.as_view(), name='search_history'),
    path('popular/', views.PopularSearchesView.as_view(), name='popular_searches'),
    
    # AJAX endpoints
    path('ajax/save/', views.save_search, name='ajax_save_search'),
    path('ajax/run/<int:search_id>/', views.run_saved_search, name='run_saved_search'),
    path('ajax/alerts/<int:search_id>/', views.toggle_email_alerts, name='toggle_alerts'),
    path('suggestions/', views.search_suggestions, name='suggestions'),
    
    # Legacy
    path('search/', views.search, name='legacy_search'),
]

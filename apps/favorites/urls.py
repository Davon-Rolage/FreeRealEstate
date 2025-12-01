from django.urls import path
from . import views

app_name = 'favorites'

urlpatterns = [
    # Favorites
    path('', views.FavoriteListView.as_view(), name='list'),
    path('favorite/<int:pk>/', views.FavoriteDetailView.as_view(), name='detail'),
    path('create/', views.FavoriteCreateView.as_view(), name='create'),
    path('favorite/<int:pk>/edit/', views.FavoriteUpdateView.as_view(), name='edit'),
    path('favorite/<int:pk>/delete/', views.FavoriteDeleteView.as_view(), name='delete'),
    
    # AJAX endpoints
    path('toggle/<int:listing_id>/', views.toggle_favorite, name='toggle'),
    path('notes/<int:favorite_id>/', views.update_notes, name='update_notes'),
    path('notes/update/', views.update_notes_by_listing, name='update_notes_by_listing'),
    path('alert/<int:favorite_id>/', views.set_price_alert, name='set_alert'),
    path('export/', views.export_favorites, name='export'),
    
    # Legacy
    path('index/', views.index, name='index'),
]

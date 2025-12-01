from django.urls import path
from . import views

app_name = 'listings'

urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('list/', views.ListingListView.as_view(), name='list'),
    path('property/<int:pk>/', views.ListingDetailView.as_view(), name='detail'),
    path('create/', views.ListingCreateView.as_view(), name='create'),
    path('property/<int:pk>/edit/', views.ListingUpdateView.as_view(), name='edit'),
    path('property/<int:pk>/delete/', views.ListingDeleteView.as_view(), name='delete'),
    path('my-listings/', views.MyListingsView.as_view(), name='my_listings'),
    path('compare/', views.CompareListingsView.as_view(), name='compare'),
    
    # AJAX endpoints
    path('toggle-favorite/<int:listing_id>/', views.toggle_favorite, name='toggle_favorite'),
    path('upload-images/', views.upload_images, name='upload_images'),
    path('delete-image/<int:image_id>/', views.delete_image, name='delete_image'),
]

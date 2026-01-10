from django.urls import path

from . import views

app_name = 'listings'

urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('list/', views.ListingListView.as_view(), name='list'),
    path('property/<slug:slug>/', views.ListingDetailView.as_view(), name='detail'),
    path('create/', views.ListingCreateView.as_view(), name='create'),
    path('property/<slug:slug>/edit/', views.ListingUpdateView.as_view(), name='edit'),
    path('property/<slug:slug>/delete/', views.ListingDeleteView.as_view(), name='delete'),
    path('my-listings/', views.MyListingsView.as_view(), name='my_listings'),
    path('compare/', views.CompareListingsView.as_view(), name='compare'),
    
    # AJAX endpoints
    path('toggle-favorite/<int:listing_id>/', views.toggle_favorite, name='toggle_favorite'),
    path('upload-images/', views.upload_images, name='upload_images'),
    path('delete-image/<int:image_id>/', views.delete_image, name='delete_image'),
    
    # API endpoints
    path('api/properties/count/', views.property_count_api, name='property_count_api'),
    path('api/properties/', views.api_properties, name='api_properties'),
    path('api/properties/recent/', views.api_recent_properties, name='api_recent_properties'),
    path('api/properties/favorites/', views.api_favorite_properties, name='api_favorite_properties'),
    path('api/properties/my-properties/', views.api_my_properties, name='api_my_properties'),
    path('api/properties/<int:property_id>/', views.api_listing_detail, name='api_listing_detail'),
    path('api/filter-options/', views.api_filter_options, name='api_filter_options'),
]

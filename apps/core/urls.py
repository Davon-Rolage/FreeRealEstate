from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    # Static pages
    path('', views.HomeView.as_view(), name='home'),
    path('about/', views.AboutView.as_view(), name='about'),
    path('contact/', views.ContactView.as_view(), name='contact'),
    path('faq/', views.FAQView.as_view(), name='faq'),
    path('terms/', views.TermsView.as_view(), name='terms'),
    path('privacy/', views.PrivacyView.as_view(), name='privacy'),
    path('mobile-app/', views.MobileAppView.as_view(), name='mobile_app'),
    
    # Property types
    path('property-types/', views.PropertyTypesView.as_view(), name='property_types'),
    path('property-types/<int:pk>/', views.PropertyTypeDetailView.as_view(), name='property_type_detail'),
    
    # AJAX endpoints
    path('track-view/<int:listing_id>/', views.track_property_view, name='track_view'),
    path('save-search/', views.save_property_search, name='save_search'),
    
    # API endpoints
    path('api/property-types/', views.api_property_types, name='api_property_types'),
    path('api/availabilities/', views.api_availabilities, name='api_availabilities'),
    
    # Language switching
    path('set-language/', views.switch_language, name='switch_language'),
    
    # Staff only
    path('changelog/', views.ChangelogView.as_view(), name='changelog'),
    path('admin-tools/', views.AdminToolsView.as_view(), name='admin_tools'),
]

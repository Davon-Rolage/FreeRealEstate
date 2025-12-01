from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('', views.index, name='index'),
    path('property/<int:listing_id>/', views.PropertyReviewCreateView.as_view(), name='property_review'),
    path('property/<int:listing_id>/delete/<int:pk>/', views.PropertyReviewDeleteView.as_view(), name='delete_property_review'),
]

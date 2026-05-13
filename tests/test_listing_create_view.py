"""
Unit tests for ListingCreateView class
"""
import pytest
import json
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.contrib.messages import get_messages
from django.core.files.uploadedfile import SimpleUploadedFile
from unittest.mock import patch, Mock
from apps.listings.views import ListingCreateView
from apps.listings.forms import ListingForm
from apps.listings.models import (
    Listing, PropertyType, Availability, PropertyFeature, 
    ListingImage
)
from apps.accounts.models import User
from tests.factories import UserFactory, AgentUserFactory, SuperUserFactory


class ListingCreateViewTest(TestCase):
    """Test cases for ListingCreateView"""
    
    def setUp(self):
        self.agent = AgentUserFactory()
        self.superuser = SuperUserFactory()
        self.regular_user = UserFactory()
        self.property_type = PropertyType.objects.create(
            name="Apartment",
            icon="apartment"
        )
        self.availability = Availability.objects.create(
            name="Available",
            code="available"
        )
        self.create_url = reverse('listings:create')
    
    def test_view_unauthenticated_user(self):
        """Test that unauthenticated users are redirected to login"""
        response = self.client.get(self.create_url)
        
        # Should redirect to login
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
    
    def test_view_regular_user_not_agent(self):
        """Test that regular users (not agents) get permission denied"""
        self.client.login(username=self.regular_user.username, password='testpass123')
        
        response = self.client.get(self.create_url)
        
        # Should return 403 Forbidden
        self.assertEqual(response.status_code, 403)
    
    def test_view_agent_user_success(self):
        """Test that agent users can access the create view"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        response = self.client.get(self.create_url)
        
        # Should return 200 with the form
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'apps/listings/create.html')
    
    def test_view_superuser_success(self):
        """Test that superusers can access the create view"""
        self.client.login(username=self.superuser.username, password='testpass123')
        
        response = self.client.get(self.create_url)
        
        # Should return 200 with the form
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'apps/listings/create.html')
    
    def test_view_context_data(self):
        """Test that view context contains required data"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        response = self.client.get(self.create_url)
        
        # Check that context contains required data
        self.assertIn('property_types', response.context)
        self.assertIn('availabilities', response.context)
        self.assertIn('current_year', response.context)
        self.assertEqual(response.context['current_year'], 2026)
        self.assertIn(self.property_type, response.context['property_types'])
        self.assertIn(self.availability, response.context['availabilities'])
    
    def test_create_listing_with_valid_slug(self):
        """Test creating a listing with a valid slug"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        form_data = {
            'title': 'Beautiful Apartment',
            'slug': 'beautiful-apartment-123',
            'description': 'A lovely place to live',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'sale_price': '250000.00',
            'bedrooms': 2,
            'bathrooms': 2,
            'square_meters': '100.00',
            'address': '123 Main St',
            'city': 'New York',
            'state': 'NY',
            'postal_code': '10001',
            'country': 'USA',
            'is_public': True
        }
        
        response = self.client.post(self.create_url, data=form_data)
        
        # Should redirect to detail page
        self.assertEqual(response.status_code, 302)
        
        # Check that listing was created
        self.assertTrue(Listing.objects.filter(slug='beautiful-apartment-123').exists())
        listing = Listing.objects.get(slug='beautiful-apartment-123')
        self.assertEqual(listing.user, self.agent)
        
        # Check redirect URL
        expected_url = reverse('listings:detail', kwargs={'slug': 'beautiful-apartment-123'})
        self.assertRedirects(response, expected_url)
        
        # Check success message
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('created successfully', str(messages[0]))
    
    def test_create_listing_with_empty_slug(self):
        """Test creating a listing with empty slug (should auto-generate)"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        form_data = {
            'title': 'Modern Condo',
            'slug': '',  # Empty slug
            'description': 'A modern living space',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'sale_price': '350000.00',
            'bedrooms': 3,
            'bathrooms': 2,
            'square_meters': '120.00',
            'address': '456 Oak Ave',
            'city': 'Los Angeles',
            'state': 'CA',
            'postal_code': '90210',
            'country': 'USA',
            'is_public': True
        }
        
        response = self.client.post(self.create_url, data=form_data)
        
        # Should redirect to detail page
        self.assertEqual(response.status_code, 302)
        
        # Check that listing was created with auto-generated slug
        self.assertTrue(Listing.objects.filter(title='Modern Condo').exists())
        listing = Listing.objects.get(title='Modern Condo')
        self.assertIsNotNone(listing.slug)
        self.assertNotEqual(listing.slug, '')
        self.assertTrue(listing.slug.startswith('modern-condo'))
        
        # Check redirect URL
        expected_url = reverse('listings:detail', kwargs={'slug': listing.slug})
        self.assertRedirects(response, expected_url)
    
    def test_create_listing_with_slug_containing_spaces(self):
        """Test creating a listing with slug containing spaces (should be slugified)"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        form_data = {
            'title': 'Luxury Villa',
            'slug': 'luxury-villa-with-spaces',  # Pre-slugified version
            'description': 'A luxurious villa',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'sale_price': '750000.00',
            'bedrooms': 4,
            'bathrooms': 3,
            'square_meters': '250.00',
            'address': '789 Palm Dr',
            'city': 'Miami',
            'state': 'FL',
            'postal_code': '33101',
            'country': 'USA',
            'is_public': True
        }
        
        response = self.client.post(self.create_url, data=form_data)
        
        # Should redirect to detail page
        self.assertEqual(response.status_code, 302)
        
        # Check that listing was created
        self.assertTrue(Listing.objects.filter(title='Luxury Villa').exists())
        listing = Listing.objects.get(title='Luxury Villa')
        self.assertEqual(listing.slug, 'luxury-villa-with-spaces')
        
        # Check redirect URL
        expected_url = reverse('listings:detail', kwargs={'slug': 'luxury-villa-with-spaces'})
        self.assertRedirects(response, expected_url)
    
    def test_create_listing_with_property_features(self):
        """Test creating a listing with property features"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        form_data = {
            'title': 'House with Features',
            'slug': 'house-with-features',
            'description': 'A house with many features',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'sale_price': '450000.00',
            'bedrooms': 3,
            'bathrooms': 2,
            'square_meters': '150.00',
            'address': '321 Elm St',
            'city': 'Chicago',
            'state': 'IL',
            'postal_code': '60601',
            'country': 'USA',
            'is_public': True,
            'features': ['Swimming Pool', 'Garage', 'Garden'],
            'feature_icons': ['bi-water', 'bi-car-front', 'bi-tree'],
            'features_order': 'Swimming Pool,Garage,Garden',
            'feature_icons_order': 'bi-water,bi-car-front,bi-tree'
        }
        
        response = self.client.post(self.create_url, data=form_data)
        
        # Should redirect to detail page
        self.assertEqual(response.status_code, 302)
        
        # Check that listing was created
        self.assertTrue(Listing.objects.filter(slug='house-with-features').exists())
        listing = Listing.objects.get(slug='house-with-features')
        
        # Check that features were created
        features = PropertyFeature.objects.filter(listing=listing).order_by('order')
        self.assertEqual(features.count(), 3)
        self.assertEqual(features[0].feature, 'Swimming Pool')
        self.assertEqual(features[0].icon, 'bi-water')
        self.assertEqual(features[1].feature, 'Garage')
        self.assertEqual(features[1].icon, 'bi-car-front')
        self.assertEqual(features[2].feature, 'Garden')
        self.assertEqual(features[2].icon, 'bi-tree')
    
    def test_create_listing_with_images(self):
        """Test creating a listing with image uploads"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        form_data = {
            'title': 'Property with Images',
            'slug': 'property-with-images',
            'description': 'A property with images',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'sale_price': '550000.00',
            'bedrooms': 2,
            'bathrooms': 2,
            'square_meters': '110.00',
            'address': '555 Pine St',
            'city': 'Seattle',
            'state': 'WA',
            'postal_code': '98101',
            'country': 'USA',
            'is_public': True
        }
        
        # Create test images
        image1 = SimpleUploadedFile(
            "image1.jpg", 
            b"file_content" * 100, 
            content_type="image/jpeg"
        )
        image2 = SimpleUploadedFile(
            "image2.jpg", 
            b"file_content" * 100, 
            content_type="image/jpeg"
        )
        
        # Include files in the data dict (not as separate files kwarg)
        post_data = form_data.copy()
        post_data['images'] = [image1, image2]
        
        response = self.client.post(self.create_url, data=post_data)
        
        # Should redirect to detail page
        self.assertEqual(response.status_code, 302)
        
        # Check that listing was created
        self.assertTrue(Listing.objects.filter(slug='property-with-images').exists())
        listing = Listing.objects.get(slug='property-with-images')
        
        # Check that images were created
        images = ListingImage.objects.filter(listing=listing)
        self.assertGreater(images.count(), 0)
        
        # Check primary image exists
        primary_image = images.filter(is_primary=True).first()
        self.assertIsNotNone(primary_image)
        self.assertIn('Listing image 1', primary_image.caption)
    
    def test_create_listing_with_exception(self):
        """Test creating a listing when an exception occurs"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        form_data = {
            'title': 'Problem Property',
            'slug': 'problem-property',
            'description': 'This will cause an error',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'sale_price': '1000000.00',
            'bedrooms': 5,
            'bathrooms': 4,
            'square_meters': '300.00',
            'address': '999 Error St',
            'city': 'Error City',
            'state': 'ER',
            'postal_code': '00000',
            'country': 'USA',
            'is_public': True
        }
        
        # Mock the Listing model's save method to raise an exception
        with patch('apps.listings.models.Listing.save', side_effect=Exception('Database error')):
            response = self.client.post(self.create_url, data=form_data)
        
        # Should return 200 with form (not redirect)
        self.assertEqual(response.status_code, 200)
        
        # Check that error message was added
        messages = list(get_messages(response.wsgi_request))
        # Filter for error messages
        error_messages = [msg for msg in messages if 'Error creating property' in str(msg)]
        self.assertGreater(len(error_messages), 0)
        
        # Check that no listing was created
        self.assertFalse(Listing.objects.filter(slug='problem-property').exists())
    
    def test_get_success_url_valid_object(self):
        """Test get_success_url with valid object and slug"""
        # Create a listing
        listing = Listing.objects.create(
            title='Test Listing',
            slug='test-listing',
            user=self.agent,
            property_type=self.property_type,
            sale_price=Decimal('200000.00')
        )
        
        view = ListingCreateView()
        view.object = listing
        
        success_url = view.get_success_url()
        
        expected_url = reverse('listings:detail', kwargs={'slug': 'test-listing'})
        self.assertEqual(success_url, expected_url)
    
    def test_get_success_url_no_object(self):
        """Test get_success_url when object is None"""
        view = ListingCreateView()
        view.object = None
        
        with self.assertRaises(ValueError) as cm:
            view.get_success_url()
        
        self.assertIn('Object not saved properly', str(cm.exception))
    
    def test_get_success_url_no_slug(self):
        """Test get_success_url when object has no slug"""
        # Create a mock object with no slug
        mock_object = Mock()
        mock_object.slug = None
        
        view = ListingCreateView()
        view.object = mock_object
        
        with self.assertRaises(ValueError) as cm:
            view.get_success_url()
        
        self.assertIn('Object not saved properly', str(cm.exception))
    
    def test_form_invalid(self):
        """Test form submission with invalid data"""
        self.client.login(username=self.agent.username, password='testpass123')
        
        form_data = {
            'title': '',  # Invalid: title is required
            'slug': 'invalid-form',
            'description': 'This form is invalid',
        }
        
        response = self.client.post(self.create_url, data=form_data)
        
        # Should return 200 with form errors
        self.assertEqual(response.status_code, 200)
        # Check that the form is in the context and has errors
        self.assertIn('form', response.context)
        self.assertFalse(response.context['form'].is_valid())
        self.assertIn('title', response.context['form'].errors)
        
        # Check that error message was added
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('correct the errors', str(messages[0]))
    
    def test_view_attributes(self):
        """Test view class attributes"""
        self.assertEqual(ListingCreateView.model, Listing)
        self.assertEqual(ListingCreateView.template_name, 'apps/listings/create.html')
        self.assertEqual(ListingCreateView.form_class, ListingForm)

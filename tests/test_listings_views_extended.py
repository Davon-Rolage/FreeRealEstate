"""
Extended tests for listings views to improve coverage
"""
import json
from django.test import TestCase, TransactionTestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.contrib.messages.middleware import MessageMiddleware
from django.contrib.sessions.middleware import SessionMiddleware
from django.urls import reverse
from django.test import Client
from unittest.mock import patch, MagicMock
from rest_framework.authtoken.models import Token
from apps.listings.views import (
    token_required, optional_token_auth, IndexView
)
from apps.listings.models import Listing, PropertyType, Availability, ListingImage
from tests.factories import UserFactory, AgentUserFactory, SuperUserFactory

User = get_user_model()


class TokenRequiredDecoratorTest(TestCase):
    """Test the token_required decorator for listings API"""
    
    def setUp(self):
        self.factory = type('Factory', (), {
            'get': lambda self, path: type('Request', (), {'META': {}})()
        })()
        self.user = UserFactory()
        self.token = Token.objects.create(user=self.user)
    
    def test_token_required_valid_token(self):
        """Test decorator with valid token"""
        @token_required
        def test_view(request):
            return {'status': 'success'}
        
        request = self.factory.get('/api/test/')
        request.META['HTTP_AUTHORIZATION'] = f'Token {self.token.key}'
        
        response = test_view(request)
        self.assertEqual(response['status'], 'success')
        self.assertEqual(request.user, self.user)
    
    def test_token_required_no_header(self):
        """Test decorator without Authorization header"""
        @token_required
        def test_view(request):
            return {'status': 'success'}
        
        request = self.factory.get('/api/test/')
        
        response = test_view(request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(json.loads(response.content)['error'], 'Authentication token required')
    
    def test_token_required_wrong_format(self):
        """Test decorator with wrong header format"""
        @token_required
        def test_view(request):
            return {'status': 'success'}
        
        request = self.factory.get('/api/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Bearer token'
        
        response = test_view(request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(json.loads(response.content)['error'], 'Authentication token required')
    
    def test_token_required_invalid_token(self):
        """Test decorator with invalid token"""
        @token_required
        def test_view(request):
            return {'status': 'success'}
        
        request = self.factory.get('/api/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Token invalidtoken'
        
        response = test_view(request)
        self.assertEqual(response.status_code, 401)
        self.assertEqual(json.loads(response.content)['error'], 'Invalid token')


class OptionalTokenAuthDecoratorTest(TestCase):
    """Test the optional_token_auth decorator"""
    
    def setUp(self):
        self.factory = RequestFactory()
        self.user = UserFactory()
        self.token = Token.objects.create(user=self.user)
    
    def test_optional_token_with_valid_token(self):
        """Test decorator with valid token"""
        @optional_token_auth
        def test_view(request):
            return {'user': request.user}
        
        request = self.factory.get('/api/test/')
        request.META['HTTP_AUTHORIZATION'] = f'Token {self.token.key}'
        
        response = test_view(request)
        self.assertEqual(response['user'], self.user)
    
    def test_optional_token_with_invalid_token(self):
        """Test decorator with invalid token continues without auth"""
        @optional_token_auth
        def test_view(request):
            return {'user': request.user}
        
        request = self.factory.get('/api/test/')
        request.META['HTTP_AUTHORIZATION'] = 'Token invalidtoken'
        request.user = None
        
        response = test_view(request)
        self.assertIsNone(response['user'])
    
    def test_optional_token_no_header(self):
        """Test decorator without header continues normally"""
        @optional_token_auth
        def test_view(request):
            return {'user': request.user}
        
        request = self.factory.get('/api/test/')
        request.user = None
        
        response = test_view(request)
        self.assertIsNone(response['user'])


class IndexViewTest(TestCase):
    """Test the index/home view"""
    
    def setUp(self):
        self.client = Client()
        self.user = UserFactory()
        self.superuser = SuperUserFactory()
        # HomeView caches homepage stats in Redis (locmem in tests); the cache
        # persists across tests, so clear it to avoid stale counts.
        from django.core.cache import cache
        cache.clear()
        
        # Create property types
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.available = Availability.objects.create(name='Available')
        
        # Create featured listings
        self.public_listing = Listing.objects.create(
            title='Public Featured',
            user=self.user,
            property_type=self.property_type,
            availability=self.available,
            is_active=True,
            is_featured=True,
            is_public=True,
            city='New York'
        )
        
        self.private_listing = Listing.objects.create(
            title='Private Featured',
            user=self.user,
            property_type=self.property_type,
            availability=self.available,
            is_active=True,
            is_featured=True,
            is_public=False,
            city='Boston'
        )
        
        self.non_featured_listing = Listing.objects.create(
            title='Non Featured',
            user=self.user,
            property_type=self.property_type,
            availability=self.available,
            is_active=True,
            is_featured=False,
            is_public=True,
            city='Chicago'
        )
    
    def test_get_queryset_regular_user(self):
        """Test queryset for regular user - only public featured listings"""
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        
        # Should only show public featured listings
        listings = response.context['featured_listings']
        self.assertEqual(len(listings), 1)
        self.assertEqual(listings[0], self.public_listing)
    
    def test_get_queryset_superuser(self):
        """Test queryset for superuser - all featured listings"""
        self.client.force_login(self.superuser)
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        
        # Should show all featured listings (public and private)
        listings = response.context['featured_listings']
        self.assertEqual(len(listings), 2)
        self.assertIn(self.public_listing, listings)
        self.assertIn(self.private_listing, listings)
    
    def test_get_context_data_regular_user(self):
        """Test context data for regular user - only counts public listings"""
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        
        context = response.context
        self.assertEqual(context['total_listings'], 2)  # Public + non-featured active
        self.assertEqual(context['total_agents'], 1)  # Only public listings
        self.assertEqual(context['total_cities'], 2)  # New York and Chicago
        self.assertIn('property_types', context)
    
    def test_get_context_data_superuser(self):
        """Test context data for superuser - counts all listings"""
        self.client.force_login(self.superuser)
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        
        context = response.context
        self.assertEqual(context['total_listings'], 3)  # All active listings
        self.assertEqual(context['total_agents'], 1)
        self.assertEqual(context['total_cities'], 3)  # New York, Boston, and Chicago
    
    def test_get_context_data_property_types(self):
        """Test property types are always included"""
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        
        property_types = response.context['property_types']
        self.assertIn(self.property_type, property_types)


class ListingDetailViewTest(TestCase):
    """Test the listing detail view"""
    
    def setUp(self):
        self.client = Client()
        self.owner = UserFactory()
        self.other_user = UserFactory()
        self.superuser = SuperUserFactory()
        
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.available = Availability.objects.create(name='Available')
        
        # Create listings
        self.public_listing = Listing.objects.create(
            title='Public Listing',
            user=self.owner,
            property_type=self.property_type,
            availability=self.available,
            is_active=True,
            is_public=True,
            slug='public-listing'
        )
        
        self.private_listing = Listing.objects.create(
            title='Private Listing',
            user=self.owner,
            property_type=self.property_type,
            availability=self.available,
            is_active=True,
            is_public=False,
            slug='private-listing'
        )
        
        self.inactive_listing = Listing.objects.create(
            title='Inactive Listing',
            user=self.owner,
            property_type=self.property_type,
            availability=self.available,
            is_active=False,
            is_public=True,
            slug='inactive-listing'
        )
    
    def test_get_public_listing_as_anonymous(self):
        """Test viewing public listing as anonymous user"""
        response = self.client.get(
            reverse('listings:detail', kwargs={'slug': 'public-listing'})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Public Listing')
    
    def test_get_private_listing_as_anonymous(self):
        """Test viewing private listing as anonymous user"""
        response = self.client.get(
            reverse('listings:detail', kwargs={'slug': 'private-listing'})
        )
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_get_private_listing_as_owner(self):
        """Test viewing private listing as owner"""
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse('listings:detail', kwargs={'slug': 'private-listing'})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Private Listing')
    
    def test_get_private_listing_as_superuser(self):
        """Test viewing private listing as superuser"""
        self.client.force_login(self.superuser)
        response = self.client.get(
            reverse('listings:detail', kwargs={'slug': 'private-listing'})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Private Listing')
    
    def test_get_inactive_listing(self):
        """Test viewing inactive listing"""
        response = self.client.get(
            reverse('listings:detail', kwargs={'slug': 'inactive-listing'})
        )
        self.assertEqual(response.status_code, 404)
    
    def test_get_nonexistent_listing(self):
        """Test viewing nonexistent listing"""
        response = self.client.get(
            reverse('listings:detail', kwargs={'slug': 'nonexistent'})
        )
        self.assertEqual(response.status_code, 404)


class ListingUpdateViewTest(TestCase):
    """Test the listing update view"""
    
    def setUp(self):
        self.client = Client()
        self.owner = UserFactory()
        self.other_user = UserFactory()
        
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.available = Availability.objects.create(name='Available')
        
        self.listing = Listing.objects.create(
            title='Original Title',
            user=self.owner,
            property_type=self.property_type,
            availability=self.available,
            is_active=True,
            is_public=True,
            slug='original-title'
        )
    
    def test_get_update_page_as_owner(self):
        """Test getting update page as owner"""
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse('listings:edit', kwargs={'slug': 'original-title'})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Original Title')
    
    def test_get_update_page_as_non_owner(self):
        """Test getting update page as non-owner"""
        self.client.force_login(self.other_user)
        response = self.client.get(
            reverse('listings:edit', kwargs={'slug': 'original-title'})
        )
        self.assertEqual(response.status_code, 403)
    
    def test_get_update_page_as_anonymous(self):
        """Test getting update page as anonymous user"""
        response = self.client.get(
            reverse('listings:edit', kwargs={'slug': 'original-title'})
        )
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_post_update_as_owner(self):
        """Test updating listing as owner"""
        self.client.force_login(self.owner)
        
        form_data = {
            'title': 'Updated Title',
            'description': 'Updated description',
            'property_type': self.property_type.id,
            'availability': self.available.id,
            'sale_price': 200000,
            'bedrooms': 2,
            'bathrooms': 2,
            'square_meters': 100,
            'address': '123 Updated St',
            'city': 'Updated City',
            'state': 'Updated State',
            'postal_code': '12345',
            'country': 'USA',
            'is_public': True,
        }
        
        response = self.client.post(
            reverse('listings:edit', kwargs={'slug': 'original-title'}),
            data=form_data
        )
        
        self.assertEqual(response.status_code, 302)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.title, 'Updated Title')
        self.assertEqual(self.listing.description, 'Updated description')


class ListingDeleteViewTest(TestCase):
    """Test the listing delete view"""
    
    def setUp(self):
        self.client = Client()
        self.owner = UserFactory()
        self.other_user = UserFactory()
        
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.available = Availability.objects.create(name='Available')
        
        self.listing = Listing.objects.create(
            title='To Delete',
            user=self.owner,
            property_type=self.property_type,
            availability=self.available,
            is_active=True,
            is_public=True,
            slug='to-delete'
        )
    
    def test_get_delete_page_as_owner(self):
        """Test getting delete confirmation page as owner"""
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse('listings:delete', kwargs={'slug': 'to-delete'})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'To Delete')
    
    def test_post_delete_as_owner(self):
        """Test deleting listing as owner"""
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('listings:delete', kwargs={'slug': 'to-delete'})
        )
        
        self.assertEqual(response.status_code, 302)
        with self.assertRaises(Listing.DoesNotExist):
            Listing.objects.get(slug='to-delete')
    
    def test_delete_as_non_owner(self):
        """Test deleting listing as non-owner"""
        self.client.force_login(self.other_user)
        response = self.client.post(
            reverse('listings:delete', kwargs={'slug': 'to-delete'})
        )
        
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Listing.objects.filter(slug='to-delete').exists())

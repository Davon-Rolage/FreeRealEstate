"""
Comprehensive unit tests for apps/listings/views.py
Targeting 100% code coverage
"""
import json
from decimal import Decimal
from io import BytesIO
from unittest.mock import patch, MagicMock

from django.test import TestCase, Client, RequestFactory
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.authtoken.models import Token
from PIL import Image

from apps.listings.models import Listing, PropertyType, Availability, ListingImage, PropertyFeature
from apps.favorites.models import Favorite
from apps.listings import views

User = get_user_model()


def create_test_image(name='test.jpg', size=(100, 100), color='red'):
    """Helper to create a test image file"""
    file = BytesIO()
    image = Image.new('RGB', size, color)
    image.save(file, 'JPEG')
    file.seek(0)
    return SimpleUploadedFile(name, file.read(), content_type='image/jpeg')


class BaseTestCase(TestCase):
    """Base test case with common setup"""
    
    @classmethod
    def setUpTestData(cls):
        cls.agent = User.objects.create_user(
            username='agent', email='agent@test.com', password='testpass123', is_agent=True
        )
        cls.superuser = User.objects.create_superuser(
            username='admin', email='admin@test.com', password='adminpass123'
        )
        cls.regular_user = User.objects.create_user(
            username='user', email='user@test.com', password='testpass123'
        )
        cls.agent2 = User.objects.create_user(
            username='agent2', email='agent2@test.com', password='testpass123', is_agent=True
        )
        cls.property_type = PropertyType.objects.create(name='House', icon='bi-house')
        cls.property_type2 = PropertyType.objects.create(name='Apartment', icon='bi-building')
        cls.availability = Availability.objects.create(name='For Sale', code='for_sale', color='#28a745')
        cls.availability2 = Availability.objects.create(name='For Rent', code='for_rent', color='#007bff')
    
    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()
        self.public_listing = Listing.objects.create(
            title='Public Property', slug='public-property', description='A public test property',
            user=self.agent, property_type=self.property_type, availability=self.availability,
            address='123 Public St', city='Test City', state='Test State', postal_code='12345',
            country='Thailand', sale_price=Decimal('250000.00'), bedrooms=3, bathrooms=2,
            square_meters=Decimal('150.00'), is_public=True, is_active=True,
            is_featured=True, furnished=True, pet_friendly=True,
        )
        self.private_listing = Listing.objects.create(
            title='Private Property', slug='private-property', description='A private test property',
            user=self.agent, property_type=self.property_type, availability=self.availability,
            address='456 Private St', city='Private City', state='Private State',
            sale_price=Decimal('350000.00'), is_public=False, is_active=True,
        )
        self.rental_listing = Listing.objects.create(
            title='Rental Property', slug='rental-property', description='A rental test property',
            user=self.agent, property_type=self.property_type2, availability=self.availability2,
            address='789 Rental St', city='Rental City', state='Rental State',
            rent_price=Decimal('1500.00'), minimum_lease_months=12, is_public=True, is_active=True,
        )


class TokenDecoratorTests(BaseTestCase):
    """Tests for token_required and optional_token_auth decorators"""
    
    def test_token_required_no_header(self):
        response = self.client.get(reverse('listings:api_favorite_properties'))
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()['error'], 'Authentication token required')
    
    def test_token_required_invalid_format(self):
        response = self.client.get(reverse('listings:api_favorite_properties'), HTTP_AUTHORIZATION='Bearer invalid')
        self.assertEqual(response.status_code, 401)
    
    def test_token_required_invalid_token(self):
        response = self.client.get(reverse('listings:api_favorite_properties'), HTTP_AUTHORIZATION='Token invalidtoken123')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()['error'], 'Invalid token')
    
    def test_token_required_valid_token(self):
        token = Token.objects.create(user=self.agent)
        response = self.client.get(reverse('listings:api_favorite_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 200)
    
    def test_optional_token_no_header(self):
        response = self.client.get(reverse('listings:api_properties'))
        self.assertEqual(response.status_code, 200)
    
    def test_optional_token_valid(self):
        token = Token.objects.create(user=self.agent)
        response = self.client.get(reverse('listings:api_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 200)
    
    def test_optional_token_invalid_continues(self):
        response = self.client.get(reverse('listings:api_properties'), HTTP_AUTHORIZATION='Token invalidtoken')
        self.assertEqual(response.status_code, 200)


class IndexViewTests(BaseTestCase):
    """Tests for IndexView"""
    
    def test_index_anonymous(self):
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('featured_listings', response.context)
    
    def test_index_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('total_listings', response.context)
    
    def test_index_regular_user(self):
        self.client.login(username='user', password='testpass123')
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
    
    def test_index_pagination(self):
        for i in range(10):
            Listing.objects.create(
                title=f'Featured {i}', slug=f'featured-index-{i}', user=self.agent,
                property_type=self.property_type, sale_price=Decimal('100000.00'),
                is_public=True, is_active=True, is_featured=True,
            )
        response = self.client.get(reverse('listings:index'))
        self.assertEqual(response.status_code, 200)
        self.assertLessEqual(len(response.context['featured_listings']), 6)


class ListingListViewTests(BaseTestCase):
    """Tests for ListingListView"""
    
    def test_list_basic(self):
        response = self.client.get(reverse('listings:list'))
        self.assertEqual(response.status_code, 200)
    
    def test_list_search(self):
        response = self.client.get(reverse('listings:list'), {'search': 'Public'})
        self.assertEqual(response.status_code, 200)
    
    def test_list_property_type_by_id(self):
        response = self.client.get(reverse('listings:list'), {'property_type': self.property_type.id})
        self.assertEqual(response.status_code, 200)
    
    def test_list_property_type_by_name(self):
        response = self.client.get(reverse('listings:list'), {'property_type': 'House'})
        self.assertEqual(response.status_code, 200)
    
    def test_list_filters(self):
        filters = {'bedrooms': '2', 'bathrooms': '1', 'min_sale_price': '100000', 'max_sale_price': '500000',
                   'square_meters': '100', 'city': 'Test', 'furnished': 'true', 'pet_friendly': 'true',
                   'featured': 'true', 'agent': 'agent'}
        response = self.client.get(reverse('listings:list'), filters)
        self.assertEqual(response.status_code, 200)
    
    def test_list_agent_nonexistent(self):
        response = self.client.get(reverse('listings:list'), {'agent': 'nonexistent'})
        self.assertEqual(response.status_code, 200)
    
    def test_list_sort_options(self):
        sorts = ['newest', 'oldest', 'sale_price_low', 'sale_price_high', 'rent_price_low',
                 'rent_price_high', 'price_low', 'price_high', 'title', '-created_at']
        for sort in sorts:
            response = self.client.get(reverse('listings:list'), {'sort': sort})
            self.assertEqual(response.status_code, 200)
    
    def test_list_authenticated_favorites(self):
        self.client.login(username='user', password='testpass123')
        Favorite.objects.create(user=self.regular_user, listing=self.public_listing)
        response = self.client.get(reverse('listings:list'))
        self.assertEqual(response.status_code, 200)
    
    def test_list_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('listings:list'))
        self.assertEqual(response.status_code, 200)
    
    def test_list_with_all_filters(self):
        response = self.client.get(reverse('listings:list'), {
            'search': 'Property', 'property_type': self.property_type.id,
            'bedrooms': '1', 'bathrooms': '1', 'min_sale_price': '100000',
            'max_sale_price': '500000', 'square_meters': '50', 'city': 'City',
            'furnished': 'true', 'pet_friendly': 'true', 'featured': 'false', 'sort': 'newest',
        })
        self.assertEqual(response.status_code, 200)


class ListingDetailViewTests(BaseTestCase):
    """Tests for ListingDetailView"""
    
    def test_detail_public(self):
        response = self.client.get(reverse('listings:detail', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 200)
    
    def test_detail_increments_view(self):
        initial = self.public_listing.view_count
        self.client.get(reverse('listings:detail', kwargs={'slug': self.public_listing.slug}))
        self.public_listing.refresh_from_db()
        self.assertEqual(self.public_listing.view_count, initial + 1)
    
    def test_detail_no_duplicate_view(self):
        self.client.get(reverse('listings:detail', kwargs={'slug': self.public_listing.slug}))
        self.public_listing.refresh_from_db()
        initial = self.public_listing.view_count
        self.client.get(reverse('listings:detail', kwargs={'slug': self.public_listing.slug}))
        self.public_listing.refresh_from_db()
        self.assertEqual(self.public_listing.view_count, initial)
    
    def test_detail_private_anonymous(self):
        response = self.client.get(reverse('listings:detail', kwargs={'slug': self.private_listing.slug}))
        self.assertEqual(response.status_code, 302)
    
    def test_detail_private_owner(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.get(reverse('listings:detail', kwargs={'slug': self.private_listing.slug}))
        self.assertEqual(response.status_code, 200)
    
    def test_detail_private_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('listings:detail', kwargs={'slug': self.private_listing.slug}))
        self.assertEqual(response.status_code, 200)
    
    def test_detail_private_other_user(self):
        self.client.login(username='user', password='testpass123')
        response = self.client.get(reverse('listings:detail', kwargs={'slug': self.private_listing.slug}))
        self.assertEqual(response.status_code, 403)
    
    def test_detail_with_favorite(self):
        self.client.login(username='user', password='testpass123')
        Favorite.objects.create(user=self.regular_user, listing=self.public_listing, notes='Test notes')
        response = self.client.get(reverse('listings:detail', kwargs={'slug': self.public_listing.slug}))
        self.assertTrue(response.context['is_favorite'])
        self.assertEqual(response.context['favorite_notes'], 'Test notes')


class ListingCreateViewTests(BaseTestCase):
    """Tests for ListingCreateView"""
    
    def test_create_anonymous(self):
        response = self.client.get(reverse('listings:create'))
        self.assertEqual(response.status_code, 302)
    
    def test_create_regular_user(self):
        self.client.login(username='user', password='testpass123')
        response = self.client.get(reverse('listings:create'))
        self.assertEqual(response.status_code, 403)
    
    def test_create_agent(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.get(reverse('listings:create'))
        self.assertEqual(response.status_code, 200)
    
    def test_create_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('listings:create'))
        self.assertEqual(response.status_code, 200)
    
    def test_create_success(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:create'), {
            'title': 'New Property', 'description': 'A new property',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 New St', 'city': 'New City', 'state': 'New State', 'sale_price': '200000.00',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Listing.objects.filter(title='New Property').exists())
    
    def test_create_with_ordered_features(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:create'), {
            'title': 'Property With Features', 'description': 'Features',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '200000.00',
            'features_order': 'Pool,Garden', 'feature_icons_order': 'bi-water,bi-tree',
        })
        self.assertEqual(response.status_code, 302)
    
    def test_create_with_unordered_features(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:create'), {
            'title': 'Property Unordered', 'description': 'Features',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '200000.00',
            'features': ['Pool', 'Garden'], 'feature_icons': ['bi-water', 'bi-tree'],
        })
        self.assertEqual(response.status_code, 302)
    
    def test_create_invalid(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:create'), {'title': ''})
        self.assertEqual(response.status_code, 200)
    
    @patch('apps.listings.views.ListingImage.objects.create')
    def test_create_with_image_error(self, mock_create):
        mock_create.side_effect = Exception('Image error')
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:create'), {
            'title': 'Property With Image Error', 'description': 'Test',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '200000.00',
            'images': [create_test_image()],
        })
        self.assertEqual(response.status_code, 302)
    
    def test_create_empty_features(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:create'), {
            'title': 'Property Empty Features', 'description': 'Test',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '200000.00',
            'features_order': ',,', 'feature_icons_order': ',,',
        })
        self.assertEqual(response.status_code, 302)


class ListingUpdateViewTests(BaseTestCase):
    """Tests for ListingUpdateView"""
    
    def test_update_owner(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.get(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 200)
    
    def test_update_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 200)
    
    def test_update_other_user(self):
        self.client.login(username='agent2', password='testpass123')
        response = self.client.get(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 403)
    
    def test_update_success(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated Property', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
        })
        self.assertEqual(response.status_code, 302)
        self.public_listing.refresh_from_db()
        self.assertEqual(self.public_listing.title, 'Updated Property')
    
    def test_update_with_ordered_features(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated Features', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'features_order': 'Pool,Garden', 'feature_icons_order': 'bi-water,bi-tree',
        })
        self.assertEqual(response.status_code, 302)
    
    def test_update_with_unordered_features(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated Unordered', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'features': ['Pool', 'Garden'], 'feature_icons': ['bi-water', 'bi-tree'],
        })
        self.assertEqual(response.status_code, 302)
    
    def test_update_delete_images(self):
        self.client.login(username='agent', password='testpass123')
        image = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image(), caption='Test')
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'images_to_delete': [image.id],
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ListingImage.objects.filter(id=image.id).exists())
    
    def test_update_delete_nonexistent_image(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'images_to_delete': [99999],
        })
        self.assertEqual(response.status_code, 302)
    
    def test_update_reorder_images(self):
        self.client.login(username='agent', password='testpass123')
        img1 = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image('img1.jpg'), order=0)
        img2 = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image('img2.jpg'), order=1)
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'image_order': f'{img2.id},{img1.id}',
        })
        self.assertEqual(response.status_code, 302)
        img1.refresh_from_db()
        img2.refresh_from_db()
        self.assertEqual(img2.order, 0)
        self.assertEqual(img1.order, 1)
    
    def test_update_invalid_image_order(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'image_order': 'invalid,order',
        })
        self.assertEqual(response.status_code, 302)
    
    @patch('apps.listings.views.ListingImage.objects.create')
    def test_update_with_image_error(self, mock_create):
        mock_create.side_effect = Exception('Image error')
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'images': [create_test_image()],
        })
        self.assertEqual(response.status_code, 302)
    
    def test_update_max_images_exceeded(self):
        self.client.login(username='agent', password='testpass123')
        for i in range(10):
            ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image(f'img{i}.jpg'), order=i)
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.public_listing.slug}), {
            'title': 'Updated', 'description': 'Updated',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '300000.00',
            'images': [create_test_image()],
        })
        self.assertEqual(response.status_code, 200)


class MyListingsViewTests(BaseTestCase):
    """Tests for MyListingsView"""
    
    def test_my_listings_anonymous(self):
        response = self.client.get(reverse('listings:my_listings'))
        self.assertEqual(response.status_code, 302)
    
    def test_my_listings_regular_user(self):
        self.client.login(username='user', password='testpass123')
        response = self.client.get(reverse('listings:my_listings'))
        self.assertEqual(response.status_code, 403)
    
    def test_my_listings_agent(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.get(reverse('listings:my_listings'))
        self.assertEqual(response.status_code, 200)
    
    def test_my_listings_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('listings:my_listings'))
        self.assertEqual(response.status_code, 200)


class CompareListingsViewTests(BaseTestCase):
    """Tests for CompareListingsView"""
    
    def test_compare_no_slugs(self):
        response = self.client.get(reverse('listings:compare'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['listings']), 0)
    
    def test_compare_empty_slugs(self):
        response = self.client.get(reverse('listings:compare'), {'slugs': ''})
        self.assertEqual(response.status_code, 200)
    
    def test_compare_valid_slugs(self):
        response = self.client.get(reverse('listings:compare'), {'slugs': f'{self.public_listing.slug},{self.rental_listing.slug}'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['listings']), 2)
    
    def test_compare_context(self):
        response = self.client.get(reverse('listings:compare'), {'slugs': f'{self.public_listing.slug},{self.rental_listing.slug}'})
        self.assertIn('has_sale_price', response.context)
        self.assertIn('has_rent_price', response.context)
    
    def test_compare_inactive_listing(self):
        inactive = Listing.objects.create(
            title='Inactive Compare', slug='inactive-compare', user=self.agent,
            property_type=self.property_type, sale_price=Decimal('100000.00'),
            is_public=True, is_active=False,
        )
        response = self.client.get(reverse('listings:compare'), {'slugs': f'{self.public_listing.slug},{inactive.slug}'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['listings']), 1)
    
    def test_compare_context_no_prices(self):
        listing_no_price = Listing.objects.create(
            title='No Price', slug='no-price-compare', user=self.agent,
            property_type=self.property_type, sale_price=None, rent_price=None,
            is_public=True, is_active=True,
        )
        response = self.client.get(reverse('listings:compare'), {'slugs': listing_no_price.slug})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['has_sale_price'])
        self.assertFalse(response.context['has_rent_price'])


class ToggleFavoriteTests(BaseTestCase):
    """Tests for toggle_favorite view"""
    
    def test_toggle_anonymous(self):
        response = self.client.post(reverse('listings:toggle_favorite', kwargs={'listing_id': self.public_listing.id}))
        self.assertEqual(response.status_code, 302)
    
    def test_toggle_add(self):
        self.client.login(username='user', password='testpass123')
        response = self.client.post(reverse('listings:toggle_favorite', kwargs={'listing_id': self.public_listing.id}))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['is_favorited'])
    
    def test_toggle_remove(self):
        self.client.login(username='user', password='testpass123')
        Favorite.objects.create(user=self.regular_user, listing=self.public_listing)
        response = self.client.post(reverse('listings:toggle_favorite', kwargs={'listing_id': self.public_listing.id}))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['is_favorited'])
    
    def test_toggle_nonexistent(self):
        self.client.login(username='user', password='testpass123')
        response = self.client.post(reverse('listings:toggle_favorite', kwargs={'listing_id': 99999}))
        self.assertIn(response.status_code, [400, 404])
    
    def test_toggle_inactive_listing(self):
        inactive_listing = Listing.objects.create(
            title='Inactive', slug='inactive-toggle', user=self.agent,
            property_type=self.property_type, sale_price=Decimal('100000.00'),
            is_public=True, is_active=False,
        )
        self.client.login(username='user', password='testpass123')
        response = self.client.post(reverse('listings:toggle_favorite', kwargs={'listing_id': inactive_listing.id}))
        self.assertIn(response.status_code, [400, 404])


class UploadImagesTests(BaseTestCase):
    """Tests for upload_images view"""
    
    def test_upload_anonymous(self):
        response = self.client.post(reverse('listings:upload_images'))
        self.assertEqual(response.status_code, 302)
    
    def test_upload_no_listing_id(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:upload_images'), {'images': create_test_image()})
        self.assertEqual(response.status_code, 400)
    
    def test_upload_invalid_request(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.get(reverse('listings:upload_images'))
        self.assertEqual(response.status_code, 400)
    
    @patch('apps.listings.views.create_thumbnail')
    def test_upload_owner(self, mock_thumbnail):
        mock_thumbnail.return_value = 'thumbnail.jpg'
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:upload_images'), {'listing_id': self.public_listing.id, 'images': create_test_image()})
        self.assertEqual(response.status_code, 200)
    
    @patch('apps.listings.views.create_thumbnail')
    def test_upload_superuser(self, mock_thumbnail):
        mock_thumbnail.return_value = 'thumbnail.jpg'
        self.client.login(username='admin', password='adminpass123')
        response = self.client.post(reverse('listings:upload_images'), {'listing_id': self.public_listing.id, 'images': create_test_image()})
        self.assertEqual(response.status_code, 200)
    
    def test_upload_other_user(self):
        self.client.login(username='agent2', password='testpass123')
        response = self.client.post(reverse('listings:upload_images'), {'listing_id': self.public_listing.id, 'images': create_test_image()})
        self.assertIn(response.status_code, [400, 404])
    
    @patch('apps.listings.views.create_thumbnail')
    @patch('apps.listings.views.ListingImage.objects.create')
    def test_upload_error_handling(self, mock_create, mock_thumbnail):
        mock_thumbnail.return_value = 'thumbnail.jpg'
        mock_create.side_effect = Exception('Upload error')
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:upload_images'), {'listing_id': self.public_listing.id, 'images': create_test_image()})
        self.assertEqual(response.status_code, 400)


class DeleteImageTests(BaseTestCase):
    """Tests for delete_image view"""
    
    def test_delete_anonymous(self):
        image = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image())
        response = self.client.post(reverse('listings:delete_image', kwargs={'image_id': image.id}))
        self.assertEqual(response.status_code, 302)
    
    def test_delete_owner(self):
        self.client.login(username='agent', password='testpass123')
        image = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image())
        response = self.client.post(reverse('listings:delete_image', kwargs={'image_id': image.id}))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(ListingImage.objects.filter(id=image.id).exists())
    
    def test_delete_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        image = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image())
        response = self.client.post(reverse('listings:delete_image', kwargs={'image_id': image.id}))
        self.assertEqual(response.status_code, 200)
    
    def test_delete_other_user(self):
        self.client.login(username='agent2', password='testpass123')
        image = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image())
        response = self.client.post(reverse('listings:delete_image', kwargs={'image_id': image.id}))
        self.assertIn(response.status_code, [400, 404])
    
    @patch('apps.listings.views.ListingImage.delete')
    def test_delete_error_handling(self, mock_delete):
        mock_delete.side_effect = Exception('Delete error')
        self.client.login(username='agent', password='testpass123')
        image = ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image())
        response = self.client.post(reverse('listings:delete_image', kwargs={'image_id': image.id}))
        self.assertEqual(response.status_code, 400)


class ListingDeleteViewTests(BaseTestCase):
    """Tests for ListingDeleteView"""
    
    def test_delete_owner_get(self):
        self.client.login(username='agent', password='testpass123')
        response = self.client.get(reverse('listings:delete', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 200)
    
    def test_delete_owner_post(self):
        self.client.login(username='agent', password='testpass123')
        listing_id = self.public_listing.id
        response = self.client.post(reverse('listings:delete', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Listing.objects.filter(id=listing_id).exists())
    
    def test_delete_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        listing_id = self.public_listing.id
        response = self.client.post(reverse('listings:delete', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Listing.objects.filter(id=listing_id).exists())
    
    def test_delete_other_user(self):
        self.client.login(username='agent2', password='testpass123')
        response = self.client.get(reverse('listings:delete', kwargs={'slug': self.public_listing.slug}))
        self.assertEqual(response.status_code, 403)


class PropertyCountApiTests(BaseTestCase):
    """Tests for property_count_api"""
    
    def test_count_anonymous(self):
        response = self.client.get(reverse('listings:property_count_api'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('count', response.json())
    
    def test_count_superuser(self):
        self.client.login(username='admin', password='adminpass123')
        response = self.client.get(reverse('listings:property_count_api'))
        self.assertEqual(response.status_code, 200)
    
    def test_count_regular_user(self):
        self.client.login(username='user', password='testpass123')
        response = self.client.get(reverse('listings:property_count_api'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('count', response.json())


class ApiPropertiesTests(BaseTestCase):
    """Tests for api_properties endpoint"""
    
    def test_api_properties_basic(self):
        response = self.client.get(reverse('listings:api_properties'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('results', data)
        self.assertIn('count', data)
    
    def test_api_properties_post(self):
        response = self.client.post(reverse('listings:api_properties'))
        self.assertEqual(response.status_code, 405)
    
    def test_api_properties_user_filter(self):
        response = self.client.get(reverse('listings:api_properties'), {'user': 'agent'})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_keywords(self):
        response = self.client.get(reverse('listings:api_properties'), {'keywords': 'Public'})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_property_types(self):
        response = self.client.get(reverse('listings:api_properties'), {'property_types': [str(self.property_type.id)]})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_invalid_property_types(self):
        response = self.client.get(reverse('listings:api_properties'), {'property_types': ['invalid']})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_availabilities(self):
        response = self.client.get(reverse('listings:api_properties'), {'availabilities': [str(self.availability.id)]})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_invalid_availabilities(self):
        response = self.client.get(reverse('listings:api_properties'), {'availabilities': ['invalid']})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_price_filters(self):
        response = self.client.get(reverse('listings:api_properties'), {
            'min_sale_price': '100000', 'max_sale_price': '500000',
            'min_rent_price': '1000', 'max_rent_price': '5000',
        })
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_detail_filters(self):
        response = self.client.get(reverse('listings:api_properties'), {
            'bedrooms': '2', 'bathrooms': '1', 'square_meters': '100',
        })
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_minimum_lease(self):
        response = self.client.get(reverse('listings:api_properties'), {'minimum_lease_months': '6'})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_boolean_filters(self):
        response = self.client.get(reverse('listings:api_properties'), {
            'furnished': 'true', 'pet_friendly': 'true', 'is_featured': 'true',
        })
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_sort_options(self):
        sorts = ['newest', 'oldest', 'created_at', '-created_at', 'sale_price_low', 'sale_price_high',
                 'rent_price_low', 'rent_price_high', 'bedrooms', 'bathrooms', 'square_meters', 'invalid']
        for sort in sorts:
            response = self.client.get(reverse('listings:api_properties'), {'sort': sort})
            self.assertEqual(response.status_code, 200)
    
    def test_api_properties_pagination(self):
        response = self.client.get(reverse('listings:api_properties'), {'page': '1', 'page_size': '5'})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('next', data)
        self.assertIn('previous', data)
    
    def test_api_properties_page_2(self):
        response = self.client.get(reverse('listings:api_properties'), {'page': '2', 'page_size': '1'})
        self.assertEqual(response.status_code, 200)
    
    def test_api_properties_authenticated(self):
        token = Token.objects.create(user=self.regular_user)
        Favorite.objects.create(user=self.regular_user, listing=self.public_listing)
        response = self.client.get(reverse('listings:api_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 200)
    
    def test_empty_property_types_list(self):
        response = self.client.get(reverse('listings:api_properties'), {'property_types': ['']})
        self.assertEqual(response.status_code, 200)
    
    def test_empty_availabilities_list(self):
        response = self.client.get(reverse('listings:api_properties'), {'availabilities': ['']})
        self.assertEqual(response.status_code, 200)


class ApiFilterOptionsTests(BaseTestCase):
    """Tests for api_filter_options endpoint"""
    
    def test_filter_options_get(self):
        response = self.client.get(reverse('listings:api_filter_options'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('property_types', data)
        self.assertIn('availabilities', data)
    
    def test_filter_options_post(self):
        response = self.client.post(reverse('listings:api_filter_options'))
        self.assertEqual(response.status_code, 405)


class ApiRecentPropertiesTests(BaseTestCase):
    """Tests for api_recent_properties endpoint"""
    
    def test_recent_get(self):
        response = self.client.get(reverse('listings:api_recent_properties'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('results', response.json())
    
    def test_recent_post(self):
        response = self.client.post(reverse('listings:api_recent_properties'))
        self.assertEqual(response.status_code, 405)
    
    def test_recent_authenticated(self):
        token = Token.objects.create(user=self.regular_user)
        response = self.client.get(reverse('listings:api_recent_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 200)
    
    def test_recent_excludes_featured(self):
        featured = Listing.objects.create(
            title='Featured Recent', slug='featured-recent', user=self.agent,
            property_type=self.property_type, sale_price=Decimal('100000.00'),
            is_public=True, is_active=True, is_featured=True,
        )
        response = self.client.get(reverse('listings:api_recent_properties'))
        self.assertEqual(response.status_code, 200)
        results = response.json()['results']
        for result in results:
            self.assertFalse(result['is_featured'])


class ApiFavoritePropertiesTests(BaseTestCase):
    """Tests for api_favorite_properties endpoint"""
    
    def test_favorites_no_auth(self):
        response = self.client.get(reverse('listings:api_favorite_properties'))
        self.assertEqual(response.status_code, 401)
    
    def test_favorites_authenticated(self):
        token = Token.objects.create(user=self.regular_user)
        Favorite.objects.create(user=self.regular_user, listing=self.public_listing)
        response = self.client.get(reverse('listings:api_favorite_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()['results']), 1)
    
    def test_favorites_post(self):
        token = Token.objects.create(user=self.regular_user)
        response = self.client.post(reverse('listings:api_favorite_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 405)


class ApiMyPropertiesTests(BaseTestCase):
    """Tests for api_my_properties endpoint"""
    
    def test_my_properties_no_auth(self):
        response = self.client.get(reverse('listings:api_my_properties'))
        self.assertEqual(response.status_code, 401)
    
    def test_my_properties_authenticated(self):
        token = Token.objects.create(user=self.agent)
        response = self.client.get(reverse('listings:api_my_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 200)
        self.assertIn('results', response.json())
    
    def test_my_properties_post(self):
        token = Token.objects.create(user=self.agent)
        response = self.client.post(reverse('listings:api_my_properties'), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 405)


class ApiListingDetailTests(BaseTestCase):
    """Tests for api_listing_detail endpoint"""
    
    def test_detail_get(self):
        response = self.client.get(reverse('listings:api_listing_detail', kwargs={'property_id': self.public_listing.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], self.public_listing.id)
    
    def test_detail_increments_view(self):
        initial = self.public_listing.view_count
        self.client.get(reverse('listings:api_listing_detail', kwargs={'property_id': self.public_listing.id}))
        self.public_listing.refresh_from_db()
        self.assertEqual(self.public_listing.view_count, initial + 1)
    
    def test_detail_nonexistent(self):
        response = self.client.get(reverse('listings:api_listing_detail', kwargs={'property_id': 99999}))
        self.assertIn(response.status_code, [404, 500])
    
    def test_detail_private(self):
        response = self.client.get(reverse('listings:api_listing_detail', kwargs={'property_id': self.private_listing.id}))
        self.assertIn(response.status_code, [404, 500])
    
    def test_detail_authenticated(self):
        token = Token.objects.create(user=self.regular_user)
        Favorite.objects.create(user=self.regular_user, listing=self.public_listing, notes='My notes')
        response = self.client.get(reverse('listings:api_listing_detail', kwargs={'property_id': self.public_listing.id}), HTTP_AUTHORIZATION=f'Token {token.key}')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['is_favorited'])
        self.assertEqual(data['favorite_notes'], 'My notes')
    
    def test_detail_post(self):
        response = self.client.post(reverse('listings:api_listing_detail', kwargs={'property_id': self.public_listing.id}))
        self.assertEqual(response.status_code, 405)
    
    def test_detail_authenticated_no_favorite(self):
        token = Token.objects.create(user=self.regular_user)
        response = self.client.get(
            reverse('listings:api_listing_detail', kwargs={'property_id': self.public_listing.id}),
            HTTP_AUTHORIZATION=f'Token {token.key}'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data['is_favorited'])
        self.assertEqual(data['favorite_notes'], '')


class BuildPropertyDataTests(BaseTestCase):
    """Tests for _build_property_data helper function"""
    
    def test_build_basic(self):
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(self.public_listing, request)
        self.assertEqual(data['id'], self.public_listing.id)
        self.assertEqual(data['title'], self.public_listing.title)
    
    def test_build_with_prefetched_favorites(self):
        request = self.factory.get('/')
        request.user = self.regular_user
        user_favorites = {self.public_listing.id: 'Test notes'}
        data = views._build_property_data(self.public_listing, request, user_favorites)
        self.assertTrue(data['is_favorited'])
        self.assertEqual(data['favorite_notes'], 'Test notes')
    
    def test_build_without_favorites(self):
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(self.public_listing, request)
        self.assertFalse(data['is_favorited'])
    
    def test_build_with_images(self):
        ListingImage.objects.create(listing=self.public_listing, image_file=create_test_image(), order=0)
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(self.public_listing, request)
        self.assertIn('images', data)
    
    def test_build_no_property_type(self):
        listing = Listing.objects.create(
            title='No Type', slug='no-type', user=self.agent,
            property_type=None, sale_price=Decimal('100000.00'), is_public=True, is_active=True,
        )
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(listing, request)
        self.assertIsNone(data['property_type'])
    
    def test_build_no_availability(self):
        listing = Listing.objects.create(
            title='No Avail', slug='no-avail', user=self.agent,
            property_type=self.property_type, availability=None,
            sale_price=Decimal('100000.00'), is_public=True, is_active=True,
        )
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(listing, request)
        self.assertIsNone(data['availability'])
    
    def test_build_with_rent_price(self):
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(self.rental_listing, request)
        self.assertEqual(data['rent_price'], float(self.rental_listing.rent_price))
    
    def test_build_anonymous_user(self):
        request = self.factory.get('/')
        request.user = AnonymousUser()
        data = views._build_property_data(self.public_listing, request)
        self.assertNotIn('is_favorited', data)
    
    def test_build_with_null_prices(self):
        listing = Listing.objects.create(
            title='Null Prices', slug='null-prices', user=self.agent,
            property_type=self.property_type, sale_price=None, rent_price=None,
            is_public=True, is_active=True,
        )
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(listing, request)
        self.assertIsNone(data['sale_price'])
        self.assertIsNone(data['rent_price'])
    
    def test_build_with_null_square_meters(self):
        listing = Listing.objects.create(
            title='Null Sqm', slug='null-sqm', user=self.agent,
            property_type=self.property_type, sale_price=Decimal('100000.00'),
            square_meters=None, is_public=True, is_active=True,
        )
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(listing, request)
        self.assertIsNone(data['square_meters'])
    
    def test_build_with_db_favorite_lookup(self):
        Favorite.objects.create(user=self.regular_user, listing=self.public_listing, notes='DB notes')
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(self.public_listing, request, None)
        self.assertTrue(data['is_favorited'])
        self.assertEqual(data['favorite_notes'], 'DB notes')
    
    def test_build_with_empty_user_favorites(self):
        request = self.factory.get('/')
        request.user = self.regular_user
        data = views._build_property_data(self.public_listing, request, {})
        self.assertFalse(data['is_favorited'])


class ErrorHandlerTests(TestCase):
    """Tests for custom error handlers"""
    
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='erroruser', email='error@test.com', password='testpass123')
    
    def test_custom_404(self):
        request = RequestFactory().get('/nonexistent/')
        request.user = AnonymousUser()
        response = views.custom_404(request, Exception())
        self.assertEqual(response.status_code, 404)
    
    def test_custom_500(self):
        request = RequestFactory().get('/')
        request.user = AnonymousUser()
        response = views.custom_500(request)
        self.assertEqual(response.status_code, 500)
    
    def test_custom_403(self):
        request = RequestFactory().get('/')
        request.user = AnonymousUser()
        response = views.custom_403(request, Exception())
        self.assertEqual(response.status_code, 403)


class ListingCreateFormValidExceptionTests(BaseTestCase):
    """Tests for exception handling in ListingCreateView.form_valid"""
    
    @patch('apps.listings.views.Listing.save')
    def test_create_form_valid_exception(self, mock_save):
        """Test exception handling when form.save() raises an exception"""
        mock_save.side_effect = Exception('Database error')
        self.client.login(username='agent', password='testpass123')
        response = self.client.post(reverse('listings:create'), {
            'title': 'Test Exception', 'description': 'Test',
            'property_type': self.property_type.id, 'availability': self.availability.id,
            'address': '123 St', 'city': 'City', 'state': 'State', 'sale_price': '200000.00',
        })
        # Should return form with errors (200) when exception occurs
        self.assertEqual(response.status_code, 200)


class CompareListingsExceptionTests(BaseTestCase):
    """Tests for exception handling in CompareListingsView"""
    
    def test_compare_invalid_slugs_type(self):
        """Test with invalid slugs that cause ValueError/TypeError"""
        # Pass empty string which triggers the exception path
        response = self.client.get(reverse('listings:compare'), {'slugs': ''})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['listings']), 0)


class ListingDeleteMethodTests(BaseTestCase):
    """Tests for ListingDeleteView.delete method"""
    
    def test_delete_method_directly(self):
        """Test the delete method is called correctly"""
        self.client.login(username='agent', password='testpass123')
        listing = Listing.objects.create(
            title='To Delete', slug='to-delete', user=self.agent,
            property_type=self.property_type, sale_price=Decimal('100000.00'),
            is_public=True, is_active=True,
        )
        listing_id = listing.id
        response = self.client.delete(reverse('listings:delete', kwargs={'slug': listing.slug}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Listing.objects.filter(id=listing_id).exists())


class PropertyCountApiExceptionTests(BaseTestCase):
    """Tests for exception handling in property_count_api"""
    
    @patch('apps.listings.views.Listing.objects.filter')
    def test_count_api_exception(self, mock_filter):
        """Test exception handling in property_count_api"""
        mock_filter.side_effect = Exception('Database error')
        response = self.client.get(reverse('listings:property_count_api'))
        self.assertEqual(response.status_code, 500)
        self.assertIn('error', response.json())

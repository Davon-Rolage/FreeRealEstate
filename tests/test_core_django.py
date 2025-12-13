"""
Tests for the core app using Django TestCase
"""
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.core.models import PropertyType, Availability, Listing, ListingImage, PropertyFeature

User = get_user_model()


class TestPropertyTypeModel(TestCase):
    """Test the PropertyType model"""
    
    def setUp(self):
        """Set up test data"""
        self.prop_type = PropertyType.objects.create(
            name='Apartment',
            icon='building',
            description='A residential unit in a building'
        )
    
    def test_property_type_creation(self):
        """Test creating a property type"""
        self.assertEqual(self.prop_type.name, 'Apartment')
        self.assertEqual(self.prop_type.icon, 'building')
        self.assertEqual(self.prop_type.description, 'A residential unit in a building')
        self.assertEqual(str(self.prop_type), 'Apartment')
    
    def test_property_type_str(self):
        """Test property type string representation"""
        prop_type = PropertyType.objects.create(name='House')
        self.assertEqual(str(prop_type), 'House')
    
    def test_property_type_unique_name(self):
        """Test that property type name is unique"""
        with self.assertRaises(Exception):
            PropertyType.objects.create(name='Apartment')


class TestAvailabilityModel(TestCase):
    """Test the Availability model"""
    
    def setUp(self):
        """Set up test data"""
        self.availability = Availability.objects.create(
            name='For Sale',
            code='for_sale',
            color='#ff0000'
        )
    
    def test_availability_creation(self):
        """Test creating an availability status"""
        self.assertEqual(self.availability.code, 'for_sale')
        self.assertEqual(self.availability.color, '#ff0000')
        self.assertEqual(str(self.availability), 'For Sale')
    
    def test_availability_default_color(self):
        """Test availability has default color"""
        availability = Availability.objects.create(name='For Rent', code='for_rent')
        self.assertEqual(availability.color, '#007bff')
    
    def test_availability_str(self):
        """Test availability string representation"""
        availability = Availability.objects.create(name='Sold', code='sold')
        self.assertEqual(str(availability), 'Sold')


class TestListingModel(TestCase):
    """Test the Listing model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.availability, _ = Availability.objects.get_or_create(code='for_sale', defaults={'name': 'For Sale'})
        
        self.listing = Listing.objects.create(
            title='Beautiful Apartment',
            description='A lovely apartment with great views',
            sale_price=Decimal('250000.00'),
            rental_price=Decimal('1500.00'),
            property_type=self.property_type,
            availability=self.availability,
            bedrooms=2,
            bathrooms=1,
            square_meters=Decimal('85.50'),
            address='123 Main St',
            city='Bangkok',
            state='Bangkok',
            postal_code='10110',
            country='Thailand',
            year_built=2020,
            user=self.user
        )
    
    def test_listing_creation(self):
        """Test creating a listing"""
        self.assertEqual(self.listing.title, 'Beautiful Apartment')
        self.assertEqual(self.listing.sale_price, Decimal('250000.00'))
        self.assertEqual(self.listing.rental_price, Decimal('1500.00'))
        self.assertEqual(self.listing.bedrooms, 2)
        self.assertFalse(self.listing.is_public)
        self.assertFalse(self.listing.is_featured)
        self.assertTrue(self.listing.is_active)
        self.assertEqual(self.listing.user, self.user)
        self.assertTrue(self.listing.slug)
        self.assertEqual(str(self.listing), 'Beautiful Apartment')
    
    def test_listing_slug_generation(self):
        """Test slug is auto-generated"""
        listing = Listing.objects.create(
            title='Test Property',
            property_type=self.property_type,
            user=self.user
        )
        self.assertTrue(listing.slug)
        self.assertIn('test-property', listing.slug)
        self.assertGreater(len(listing.slug), len('test-property'))
    
    def test_listing_slug_uniqueness(self):
        """Test slug uniqueness"""
        listing1 = Listing.objects.create(
            title='Same Title',
            property_type=self.property_type,
            user=self.user
        )
        listing2 = Listing.objects.create(
            title='Same Title',
            property_type=self.property_type,
            user=self.user
        )
        self.assertNotEqual(listing1.slug, listing2.slug)
    
    def test_listing_search_text(self):
        """Test search_text field is populated"""
        listing = Listing.objects.create(
            title='Ocean View Villa',
            description='Luxury villa with ocean views',
            address='456 Beach Road',
            city='Phuket',
            property_type=self.property_type,
            user=self.user
        )
        self.assertIn('Ocean View Villa', listing.search_text)
        self.assertIn('Luxury villa with ocean views', listing.search_text)
        self.assertIn('456 Beach Road', listing.search_text)
        self.assertIn('Phuket', listing.search_text)
    
    def test_listing_get_absolute_url(self):
        """Test get_absolute_url method"""
        expected_url = reverse('listings:detail', kwargs={'slug': self.listing.slug})
        self.assertEqual(self.listing.get_absolute_url(), expected_url)
    
    def test_listing_ordering(self):
        """Test listings are ordered by created_at descending"""
        listing1 = Listing.objects.create(
            title='First Property',
            property_type=self.property_type,
            user=self.user
        )
        listing2 = Listing.objects.create(
            title='Second Property',
            property_type=self.property_type,
            user=self.user
        )
        listings = list(Listing.objects.all())
        # Verify they are ordered by created_at descending
        for i in range(len(listings) - 1):
            self.assertGreaterEqual(listings[i].created_at, listings[i+1].created_at)
    
    def test_listing_view_count(self):
        """Test view count functionality"""
        self.assertEqual(self.listing.view_count, 0)
        
        self.listing.view_count += 1
        self.listing.save()
        self.listing.refresh_from_db()
        
        self.assertEqual(self.listing.view_count, 1)
    
    def test_listing_boolean_fields(self):
        """Test boolean fields"""
        listing = Listing.objects.create(
            title='Fully Equipped House',
            property_type=self.property_type,
            user=self.user,
            garage=True,
            pool=True,
            garden=True,
            furnished=True,
            pet_friendly=True
        )
        self.assertTrue(listing.garage)
        self.assertTrue(listing.pool)
        self.assertTrue(listing.garden)
        self.assertTrue(listing.furnished)
        self.assertTrue(listing.pet_friendly)


class TestListingImageModel(TestCase):
    """Test the ListingImage model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.availability, _ = Availability.objects.get_or_create(code='for_sale', defaults={'name': 'For Sale'})
        self.listing = Listing.objects.create(
            title='Test Property',
            property_type=self.property_type,
            availability=self.availability,
            user=self.user
        )
    
    def test_listing_image_creation(self):
        """Test creating a listing image"""
        image = ListingImage.objects.create(
            listing=self.listing,
            caption='Front view',
            is_primary=True,
            order=0
        )
        self.assertEqual(image.listing, self.listing)
        self.assertEqual(image.caption, 'Front view')
        self.assertTrue(image.is_primary)
        self.assertEqual(image.order, 0)
        self.assertEqual(str(image), f"{self.listing.title} - Listing Image 0")
    
    def test_listing_image_ordering(self):
        """Test images are ordered by order field"""
        img1 = ListingImage.objects.create(listing=self.listing, order=2)
        img2 = ListingImage.objects.create(listing=self.listing, order=0)
        img3 = ListingImage.objects.create(listing=self.listing, order=1)
        
        images = list(ListingImage.objects.all())
        self.assertEqual(images[0], img2)
        self.assertEqual(images[1], img3)
        self.assertEqual(images[2], img1)
    
    def test_multiple_primary_images(self):
        """Test multiple images can be marked as primary"""
        img1 = ListingImage.objects.create(listing=self.listing, is_primary=True, order=0)
        img2 = ListingImage.objects.create(listing=self.listing, is_primary=True, order=1)
        
        self.assertTrue(img1.is_primary)
        self.assertTrue(img2.is_primary)


class TestPropertyFeatureModel(TestCase):
    """Test the PropertyFeature model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123'
        )
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.availability, _ = Availability.objects.get_or_create(code='for_sale', defaults={'name': 'For Sale'})
        self.listing = Listing.objects.create(
            title='Test Property',
            property_type=self.property_type,
            availability=self.availability,
            user=self.user
        )
    
    def test_property_feature_creation(self):
        """Test creating a property feature"""
        feature = PropertyFeature.objects.create(
            listing=self.listing,
            feature='Air Conditioning',
            icon='snowflake'
        )
        self.assertEqual(feature.listing, self.listing)
        self.assertEqual(feature.feature, 'Air Conditioning')
        self.assertEqual(feature.icon, 'snowflake')
        self.assertEqual(str(feature), f"{self.listing.title} - Air Conditioning")
    
    def test_property_feature_without_icon(self):
        """Test creating feature without icon"""
        feature = PropertyFeature.objects.create(
            listing=self.listing,
            feature='Balcony'
        )
        self.assertEqual(feature.icon, '')
    
    def test_multiple_features_per_listing(self):
        """Test multiple features for a listing"""
        feature1 = PropertyFeature.objects.create(listing=self.listing, feature='WiFi')
        feature2 = PropertyFeature.objects.create(listing=self.listing, feature='Parking')
        feature3 = PropertyFeature.objects.create(listing=self.listing, feature='Gym')
        
        self.assertEqual(self.listing.propertyfeature_set.count(), 3)
        features = list(self.listing.propertyfeature_set.all())
        self.assertIn(feature1, features)
        self.assertIn(feature2, features)
        self.assertIn(feature3, features)


class TestCoreViews(TestCase):
    """Test the core app views"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        self.property_type = PropertyType.objects.create(name='Apartment')
        self.availability, _ = Availability.objects.get_or_create(code='for_sale', defaults={'name': 'For Sale'})
        
        self.listing = Listing.objects.create(
            title='Test Property',
            description='A test property',
            sale_price=Decimal('200000.00'),
            property_type=self.property_type,
            availability=self.availability,
            user=self.user
        )
    
    def test_home_view(self):
        """Test home page view"""
        url = reverse('core:home')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_listing_list_view(self):
        """Test listing list view"""
        url = reverse('listings:list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_listing_detail_view(self):
        """Test listing detail view"""
        # Make listing public so it's accessible without login
        self.listing.is_public = True
        self.listing.save()
        
        url = reverse('listings:detail', kwargs={'slug': self.listing.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.listing.title)
    
    def test_listing_detail_view_nonexistent(self):
        """Test listing detail view for non-existent listing"""
        url = reverse('listings:detail', kwargs={'slug': 'nonexistent-slug'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)
    
    def test_listing_create_view_get(self):
        """Test listing create view GET"""
        # Make user an agent to allow listing creation
        self.user.is_agent = True
        self.user.save()
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('listings:create')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_listing_create_view_post(self):
        """Test listing create view POST"""
        # Make user an agent to allow listing creation
        self.user.is_agent = True
        self.user.save()
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('listings:create')
        data = {
            'title': 'New Test Property',
            'description': 'A great property',
            'sale_price': '300000.00',
            'property_type': self.property_type.pk,
            'availability': self.availability.pk,
            'bedrooms': 3,
            'bathrooms': 2,
            'square_meters': '120.00',
            'parking_spaces': 3,
            'address': '789 New St',
            'city': 'Chiang Mai',
            'state': 'Chiang Mai',
            'postal_code': '50000',
            'country': 'Thailand'
        }
        response = self.client.post(url, data)
        
        self.assertTrue(Listing.objects.filter(title='New Test Property').exists())
        new_listing = Listing.objects.get(title='New Test Property')
        self.assertEqual(new_listing.user, self.user)
        self.assertEqual(new_listing.sale_price, Decimal('300000.00'))

    def test_listing_create_view_with_minimum_required_info_post(self):
        """Test listing create view POST with minimum required fields only"""
        # Make user an agent to allow listing creation
        self.user.is_agent = True
        self.user.save()
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('listings:create')
        # Only send the absolute minimum required fields
        data = {
            'title': 'Minimal Test Property',
            'property_type': self.property_type.pk,
            'sale_price': '100000.00',  # Either sale_price or rental_price is required
        }
        response = self.client.post(url, data)
        
        # Check the listing was created with only minimum data
        self.assertTrue(Listing.objects.filter(title='Minimal Test Property').exists())
        new_listing = Listing.objects.get(title='Minimal Test Property')
        self.assertEqual(new_listing.user, self.user)
        self.assertEqual(new_listing.property_type, self.property_type)
        self.assertEqual(new_listing.sale_price, Decimal('100000.00'))
        # Check defaults are applied correctly
        self.assertEqual(new_listing.parking_spaces, 0)
        self.assertFalse(new_listing.furnished)
        self.assertFalse(new_listing.pet_friendly)
        self.assertTrue(new_listing.is_active)
        self.assertFalse(new_listing.is_public)  # Default is False

    
    def test_listing_update_view(self):
        """Test listing update view"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('listings:edit', kwargs={'slug': self.listing.slug})
        data = {
            'title': 'Updated Property Title',
            'description': 'Updated description',
            'sale_price': '350000.00',
            'property_type': self.listing.property_type.pk,
            'bedrooms': 4,
            'bathrooms': 3
        }
        response = self.client.post(url, data)
        
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.title, 'Updated Property Title')
        self.assertEqual(self.listing.description, 'Updated description')
        self.assertEqual(self.listing.sale_price, Decimal('350000.00'))
        self.assertEqual(self.listing.bedrooms, 4)
    
    def test_listing_delete_view(self):
        """Test listing delete view"""
        self.client.login(username=self.user.email, password='testpass123')
        
        url = reverse('listings:delete', kwargs={'slug': self.listing.slug})
        response = self.client.post(url)
        
        self.assertFalse(Listing.objects.filter(pk=self.listing.pk).exists())
    
    def test_listing_search_view(self):
        """Test listing search functionality"""
        url = reverse('search:search')
        response = self.client.get(url, {'q': 'apartment'})
        self.assertEqual(response.status_code, 200)

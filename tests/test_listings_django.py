"""
Django model tests for listings app
"""
import pytest
import unittest
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from apps.listings.models import Listing, ListingImage, PropertyType, PropertyFeature
from tests.factories import ListingFactory, ListingImageFactory, UserFactory


class PropertyTypeModelTest(TestCase):
    """Test PropertyType model"""
    
    def setUp(self):
        self.property_type = PropertyType.objects.create(
            name="Apartment",
            icon="apartment-icon"
        )
    
    def test_property_type_creation(self):
        self.assertEqual(self.property_type.name, "Apartment")
        self.assertEqual(self.property_type.icon, "apartment-icon")
    
    def test_property_type_str(self):
        self.assertEqual(str(self.property_type), "Apartment")


class AmenityModelTest(TestCase):
    """Test PropertyFeature model"""
    
    def setUp(self):
        self.property = ListingFactory()
        self.amenity = PropertyFeature.objects.create(
            listing=self.property,
            feature="Swimming Pool",
            icon="pool-icon",
            order=1
        )
    
    def test_amenity_creation(self):
        self.assertEqual(self.amenity.feature, "Swimming Pool")
        self.assertEqual(self.amenity.icon, "pool-icon")
        self.assertEqual(self.amenity.order, 1)
    
    def test_amenity_str(self):
        expected = f"{self.property.title} - Swimming Pool"
        self.assertEqual(str(self.amenity), expected)


class PropertyModelTest(TestCase):
    """Test Property model"""
    
    def setUp(self):
        self.owner = UserFactory()
        self.property_type = PropertyType.objects.create(
            name="Apartment",
            icon="apartment"
        )
        self.property = ListingFactory(
            user=self.owner,
            property_type=self.property_type,
            title="Test Property",
            description="A nice test property",
            sale_price=Decimal('250000.00'),
            square_meters=120,
            bedrooms=2,
            bathrooms=1,
        )
    
    def test_property_creation(self):
        self.assertEqual(self.property.user, self.owner)
        self.assertEqual(self.property.property_type, self.property_type)
        self.assertEqual(self.property.title, "Test Property")
        self.assertEqual(self.property.sale_price, Decimal('250000.00'))
        self.assertEqual(str(self.property), "Test Property")
    
    def test_property_slug_generation(self):
        self.assertTrue(self.property.slug)
        self.assertIn("test-property", self.property.slug)
    
    def test_property_unique_slug(self):
        # Create another property with similar title
        property2 = ListingFactory(
            user=self.owner,
            property_type=self.property_type,
            title="Test Property"
        )
        self.assertNotEqual(self.property.slug, property2.slug)
    
    def test_property_price_validation(self):
        # Create instances without triggering validation by building first
        property_negative_sale_price: Listing = ListingFactory.build(
            sale_price=-100_000,
        )
        property_negative_rent_price: Listing = ListingFactory.build(
            rent_price=-50_000
        )
        # Now test that save() raises ValidationError
        with self.assertRaises(ValidationError):
            property_negative_sale_price.save()
        with self.assertRaises(ValidationError):
            property_negative_rent_price.save()
    
    def test_property_area_validation(self):
        property_negative_area = ListingFactory.build(
            square_meters=-100,
        )
        with self.assertRaises(ValidationError):
            property_negative_area.save()
    
    def test_property_active_manager(self):
        # Create active and inactive properties
        active_property = ListingFactory(is_active=True)
        inactive_property = ListingFactory(is_active=False)
        
        active_properties = Listing.objects.active()
        self.assertIn(active_property, active_properties)
        self.assertNotIn(inactive_property, active_properties)
    
    def test_property_featured_manager(self):
        # Create featured and non-featured properties
        featured_property = ListingFactory(is_featured=True)
        regular_property = ListingFactory(is_featured=False)
        
        featured_properties = Listing.objects.featured()
        self.assertIn(featured_property, featured_properties)
        self.assertNotIn(regular_property, featured_properties)
    
    def test_property_for_sale_manager(self):
        # Create sale and rental properties
        sale_property = ListingFactory(sale_price=Decimal('250000'), rent_price=None)
        rental_property = ListingFactory(sale_price=None, rent_price=Decimal('1500'))
        
        sale_properties = Listing.objects.filter(sale_price__isnull=False)
        self.assertIn(sale_property, sale_properties)
        self.assertNotIn(rental_property, sale_properties)
    
    def test_property_for_rent_manager(self):
        # Create sale and rental properties
        sale_property = ListingFactory(sale_price=Decimal('250000'), rent_price=None)
        rental_property = ListingFactory(sale_price=None, rent_price=Decimal('1500'))
        
        rental_properties = Listing.objects.filter(rent_price__isnull=False)
        self.assertIn(rental_property, rental_properties)
        self.assertNotIn(sale_property, rental_properties)
    
    def test_property_price_range_filter(self):
        cheap_property = ListingFactory(sale_price=Decimal('100000.00'))
        expensive_property = ListingFactory(sale_price=Decimal('500000.00'))
        
        # Test price range filter
        results = Listing.objects.filter(
            sale_price__gte=Decimal('200000.00'),
            sale_price__lte=Decimal('300000.00')
        )
        self.assertIn(self.property, results)
        self.assertNotIn(cheap_property, results)
        self.assertNotIn(expensive_property, results)


class ListingImageModelTest(TestCase):
    """Test ListingImage model"""
    
    def setUp(self):
        self.property = ListingFactory()
        self.image = ListingImageFactory(
            listing=self.property,
            order=1,
            is_primary=True
        )
    
    def test_property_image_creation(self):
        self.assertEqual(self.image.listing, self.property)
        self.assertEqual(self.image.order, 1)
        self.assertTrue(self.image.is_primary)
    
    def test_property_image_str(self):
        expected = f"{self.property.title} - Listing Image 1"
        self.assertEqual(str(self.image), expected)
    
    def test_primary_image_manager(self):
        # Create primary and secondary images
        primary_image = ListingImageFactory(
            listing=self.property,
            is_primary=True,
            order=1
        )
        secondary_image = ListingImageFactory(
            listing=self.property,
            is_primary=False,
            order=2
        )
        
        primary_images = ListingImage.objects.primary()
        self.assertIn(primary_image, primary_images)
        self.assertNotIn(secondary_image, primary_images)
    
    def test_auto_order_assignment(self):
        # Clear existing images to start fresh
        self.property.images.all().delete()
        
        # Create images without specifying order - they should auto-increment
        image1 = ListingImageFactory(
            listing=self.property
        )
        image2 = ListingImageFactory(
            listing=self.property
        )
        
        # Images should be ordered automatically
        self.assertEqual(image1.order, 1)
        self.assertEqual(image2.order, 2)


class PropertyModelMethodsTest(TestCase):
    """Test Property model methods"""
    
    def setUp(self):
        self.property = ListingFactory()
    
    def test_get_primary_image(self):
        # Create primary and secondary images
        primary_image = ListingImageFactory(
            listing=self.property,
            is_primary=True,
            order=1
        )
        secondary_image = ListingImageFactory(
            listing=self.property,
            is_primary=False,
            order=2
        )
        
        # Should return primary image
        self.assertEqual(self.property.get_primary_image(), primary_image)
        
        # If no primary image, should return first image by order
        primary_image.is_primary = False
        primary_image.save()
        # secondary_image has order=2, but there might be other images
        # Get the first image by order
        first_image = self.property.images.order_by('order').first()
        self.assertEqual(self.property.get_primary_image(), first_image)
    
    def test_get_absolute_url(self):
        url = self.property.get_absolute_url()
        self.assertIn(f"/property/{self.property.slug}/", url)
    
    def test_get_price_display_sale(self):
        self.property.sale_price = Decimal('250000.00')
        self.property.save()
        self.assertEqual(self.property.get_price_display(), "$250,000")
    
    def test_get_price_display_rent(self):
        # Clear sale price to ensure rental price is used
        self.property.sale_price = None
        self.property.rent_price = Decimal('1500.00')
        self.property.save()
        self.assertEqual(self.property.get_price_display(), "$1,500/month")
    
    def test_is_favorited_by_user(self):
        user = UserFactory()
        
        # Initially not favorited
        self.assertFalse(self.property.is_favorited_by_user(user))
        
        # Add to favorites
        from apps.favorites.models import Favorite
        Favorite.objects.create(user=user, listing=self.property)
        
        # Now should be favorited
        self.assertTrue(self.property.is_favorited_by_user(user))

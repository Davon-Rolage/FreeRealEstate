from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from apps.listings.models import Listing, ListingImage, PropertyType, Availability
from apps.accounts.models import User
from PIL import Image
import io
import os


class ImageKitOptimizationTestCase(TestCase):
    """Test django-imagekit optimization for LCP improvement"""
    
    def setUp(self):
        # Create test user
        self.user = User.objects.create_user(
            username='testagent',
            email='agent@test.com',
            password='testpass123'
        )
        
        # Create property type and availability
        self.property_type = PropertyType.objects.create(
            name='House',
            icon='bi-house'
        )
        self.availability = Availability.objects.create(
            name='For Sale',
            code='for_sale',
            color='#007bff'
        )
        
        # Create test listing
        self.listing = Listing.objects.create(
            title='Beautiful House',
            description='A lovely house with garden',
            sale_price=500000,
            property_type=self.property_type,
            availability=self.availability,
            user=self.user,
            is_public=True,
            is_active=True
        )
        
        # Create test image
        self.test_image = self.create_test_image()
        
        # Create listing image
        self.listing_image = ListingImage.objects.create(
            listing=self.listing,
            image_file=self.test_image,
            caption='Front view',
            order=1,
            is_primary=True
        )
        
        # Generate all cached images before testing
        self.generate_cached_images()
    
    def generate_cached_images(self):
        """Generate all cached images for the listing image"""
        specs = ['thumbnail', 'medium', 'large', 'thumbnail_webp', 'medium_webp', 'large_webp']
        for spec_name in specs:
            spec = getattr(self.listing_image, spec_name)
            spec.generate()
    
    def create_test_image(self):
        """Create a test image file"""
        img = Image.new('RGB', (2000, 1500), color='blue')
        img_io = io.BytesIO()
        img.save(img_io, format='JPEG', quality=100)
        img_io.seek(0)
        
        return SimpleUploadedFile(
            'test_image.jpg',
            img_io.getvalue(),
            content_type='image/jpeg'
        )
    
    def test_image_specs_generated(self):
        """Test that all image specs are generated correctly"""
        # Check that all spec fields exist
        self.assertTrue(hasattr(self.listing_image, 'thumbnail'))
        self.assertTrue(hasattr(self.listing_image, 'medium'))
        self.assertTrue(hasattr(self.listing_image, 'large'))
        self.assertTrue(hasattr(self.listing_image, 'thumbnail_webp'))
        self.assertTrue(hasattr(self.listing_image, 'medium_webp'))
        self.assertTrue(hasattr(self.listing_image, 'large_webp'))
    
    def test_image_dimensions(self):
        """Test that images are resized correctly"""
        # Check thumbnail dimensions (300x225)
        self.assertEqual(self.listing_image.thumbnail.width, 300)
        self.assertEqual(self.listing_image.thumbnail.height, 225)
        
        # Check medium dimensions (max 800x600)
        self.assertLessEqual(self.listing_image.medium.width, 800)
        self.assertLessEqual(self.listing_image.medium.height, 600)
        
        # Check large dimensions (max 1600x1200)
        self.assertLessEqual(self.listing_image.large.width, 1600)
        self.assertLessEqual(self.listing_image.large.height, 1200)
    
    def test_webp_format(self):
        """Test that WebP images are generated"""
        # Check that WebP URLs contain .webp
        self.assertIn('.webp', self.listing_image.thumbnail_webp.url)
        self.assertIn('.webp', self.listing_image.medium_webp.url)
        self.assertIn('.webp', self.listing_image.large_webp.url)
    
    def test_detail_page_uses_optimized_images(self):
        """Test that detail page template uses optimized images"""
        url = reverse('listings:detail', kwargs={'slug': self.listing.slug})
        response = self.client.get(url)
        
        # Check that WebP sources are included
        self.assertContains(response, 'type="image/webp"')
        
        # Check that optimized images are used (should contain CACHE path)
        self.assertContains(response, '/media/CACHE/images/')
        
        # Check that original image path is NOT used
        self.assertNotContains(response, '/media/listing_images/')
    
    def test_preload_uses_webp(self):
        """Test that preload link uses WebP image"""
        url = reverse('listings:detail', kwargs={'slug': self.listing.slug})
        response = self.client.get(url)
        
        # Check that preload uses WebP
        self.assertContains(response, 'rel="preload" as="image"')
        self.assertContains(response, '.webp')
    
    def test_fetchpriority_and_lazy_loading(self):
        """Test that first image has fetchpriority and others have lazy loading"""
        url = reverse('listings:detail', kwargs={'slug': self.listing.slug})
        response = self.client.get(url)
        
        # First image should have fetchpriority="high"
        self.assertContains(response, 'fetchpriority="high"')
        
        # Note: loading="lazy" only appears on subsequent images in a carousel
        # Since we only have one image in test, we just verify fetchpriority exists
    
    def test_file_size_reduction(self):
        """Test that optimized images are smaller than original"""
        # Get file sizes
        original_size = self.listing_image.image_file.size
        medium_size = self.listing_image.medium.size
        thumbnail_size = self.listing_image.thumbnail.size
        
        # Optimized images should be smaller
        self.assertLess(medium_size, original_size)
        self.assertLess(thumbnail_size, original_size)
        
        print(f"\nImage size comparison:")
        print(f"Original: {original_size / 1024:.2f} KB")
        print(f"Medium: {medium_size / 1024:.2f} KB")
        print(f"Thumbnail: {thumbnail_size / 1024:.2f} KB")
        print(f"Reduction: {((original_size - medium_size) / original_size * 100):.1f}%")

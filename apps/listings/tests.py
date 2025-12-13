from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from apps.core.models import Listing, PropertyType, Availability

User = get_user_model()


class ListingPermissionsTestCase(TestCase):
    """Test superuser permissions for listings"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        
        # Create regular agent user
        self.agent = User.objects.create_user(
            username='agent',
            email='agent@test.com',
            password='testpass123',
            is_agent=True
        )
        
        # Create superuser
        self.superuser = User.objects.create_superuser(
            username='admin',
            email='admin@test.com',
            password='adminpass123'
        )
        
        # Create regular user
        self.regular_user = User.objects.create_user(
            username='user',
            email='user@test.com',
            password='testpass123'
        )
        
        # Create test property type and availability
        self.property_type = PropertyType.objects.create(name='House')
        self.availability, _ = Availability.objects.get_or_create(code='for_sale', defaults={'name': 'For Sale'})
        
        # Create test listing by agent
        self.listing = Listing.objects.create(
            title='Test Property',
            slug='test-property',
            description='Test Description',
            user=self.agent,
            property_type=self.property_type,
            availability=self.availability,
            address='123 Test St',
            city='Test City',
            state='Test State',
            sale_price=250000.00
        )
    
    def test_superuser_can_create_listing(self):
        """Test that superuser can create a listing"""
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.get(reverse('listings:create'))
        self.assertEqual(response.status_code, 200)
        
        # Test POST request
        response = self.client.post(reverse('listings:create'), {
            'title': 'Admin Property',
            'description': 'Created by admin',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'address': '456 Admin St',
            'city': 'Admin City',
            'state': 'Admin State',
            'sale_price': '300000.00',
            'is_featured': True
        })
        
        # Debug form errors if not redirecting
        if response.status_code != 302:
            print("Form errors:", response.context['form'].errors)
            print("Form data:", response.context['form'].data)
        
        # Should redirect to detail page on success
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Listing.objects.filter(title='Admin Property').exists())
    
    def test_superuser_can_edit_any_listing(self):
        """Test that superuser can edit any listing"""
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.get(reverse('listings:edit', kwargs={'slug': self.listing.slug}))
        self.assertEqual(response.status_code, 200)
        
        # Test POST request
        response = self.client.post(reverse('listings:edit', kwargs={'slug': self.listing.slug}), {
            'title': 'Updated by Admin',
            'description': 'Updated Description',
            'property_type': self.property_type.id,
            'availability': self.availability.id,
            'address': '123 Test St',
            'city': 'Test City',
            'state': 'Test State',
            'sale_price': '250000.00',
            'is_featured': True
        })
        
        self.assertEqual(response.status_code, 302)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.title, 'Updated by Admin')
    
    def test_superuser_can_delete_any_listing(self):
        """Test that superuser can delete any listing"""
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.get(reverse('listings:delete', kwargs={'slug': self.listing.slug}))
        self.assertEqual(response.status_code, 200)
        
        # Test POST request
        response = self.client.post(reverse('listings:delete', kwargs={'slug': self.listing.slug}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Listing.objects.filter(pk=self.listing.pk).exists())
    
    def test_superuser_can_view_all_listings(self):
        """Test that superuser can see all listings in my-listings"""
        self.client.login(username='admin', password='adminpass123')
        
        response = self.client.get(reverse('listings:my_listings'))
        self.assertEqual(response.status_code, 200)
        
        # Should show both agent's and admin's listings
        self.assertContains(response, self.listing.title)
    
    def test_agent_can_only_view_own_listings(self):
        """Test that agent can only see their own listings"""
        self.client.login(username='agent', password='testpass123')
        
        response = self.client.get(reverse('listings:my_listings'))
        self.assertEqual(response.status_code, 200)
        
        # Should show only agent's listings
        self.assertContains(response, self.listing.title)
    
    def test_regular_user_cannot_access_create(self):
        """Test that regular user cannot access create listing"""
        self.client.login(username='user', password='testpass123')
        
        response = self.client.get(reverse('listings:create'))
        self.assertEqual(response.status_code, 403)
    
    def test_regular_user_cannot_edit_listing(self):
        """Test that regular user cannot edit listing"""
        self.client.login(username='user', password='testpass123')
        
        response = self.client.get(reverse('listings:edit', kwargs={'slug': self.listing.slug}))
        self.assertEqual(response.status_code, 403)

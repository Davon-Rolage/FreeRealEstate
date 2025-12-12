"""
Tests for the accounts app using Django TestCase
"""
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import ValidationError
from apps.accounts.models import Profile, User

User = get_user_model()


class TestUserModel(TestCase):
    """Test the User model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        self.agent_user = User.objects.create_user(
            email='agent@example.com',
            username='agentuser',
            password='testpass123',
            first_name='Agent',
            last_name='User',
            is_agent=True
        )
    
    def test_user_creation(self):
        """Test creating a user with email"""
        self.assertEqual(self.user.email, 'test@example.com')
        self.assertEqual(self.user.username, 'testuser')
        self.assertTrue(self.user.check_password('testpass123'))
        self.assertFalse(self.user.is_agent)
        self.assertFalse(self.user.is_verified)
    
    def test_user_str(self):
        """Test user string representation"""
        self.assertEqual(str(self.user), 'test@example.com')
    
    def test_create_superuser(self):
        """Test creating a superuser"""
        admin_user = User.objects.create_superuser(
            email='admin@example.com',
            username='admin',
            password='adminpass123'
        )
        self.assertTrue(admin_user.is_superuser)
        self.assertTrue(admin_user.is_staff)
        self.assertEqual(admin_user.email, 'admin@example.com')
    
    def test_user_email_unique(self):
        """Test that email field is unique"""
        with self.assertRaises(Exception):
            User.objects.create_user(
                email='test@example.com',
                username='testuser2',
                password='testpass123'
            )


class TestProfileModel(TestCase):
    """Test the Profile model"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        self.agent_user = User.objects.create_user(
            email='agent@example.com',
            username='agentuser',
            password='testpass123',
            first_name='Agent',
            last_name='User',
            is_agent=True
        )
    
    def test_profile_creation(self):
        """Test creating a profile for a user"""
        profile = Profile.objects.create(
            user=self.user,
            bio='Test bio',
            phone='1234567890',
            location='Test City'
        )
        self.assertEqual(profile.user, self.user)
        self.assertEqual(profile.bio, 'Test bio')
        self.assertEqual(profile.phone, '1234567890')
        self.assertEqual(profile.location, 'Test City')
        self.assertEqual(str(profile), f"{self.user.email} Profile")
    
    def test_profile_str(self):
        """Test profile string representation"""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(str(profile), f"{self.user.email} Profile")
    
    def test_is_agent_profile(self):
        """Test is_agent_profile property"""
        user_profile = Profile.objects.create(user=self.user)
        agent_profile = Profile.objects.create(user=self.agent_user)
        
        self.assertFalse(user_profile.is_agent_profile)
        self.assertTrue(agent_profile.is_agent_profile)
    
    def test_display_name(self):
        """Test display_name property"""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(profile.display_name, 'Test User')
        
        self.user.first_name = ''
        self.user.last_name = ''
        self.user.save()
        profile.refresh_from_db()
        self.assertEqual(profile.display_name, self.user.username)
    
    def test_has_complete_agent_profile(self):
        """Test has_complete_agent_profile property"""
        # Regular user should return False
        user_profile = Profile.objects.create(user=self.user)
        self.assertFalse(user_profile.has_complete_agent_profile)
        
        # Agent without required fields should return False
        agent_profile = Profile.objects.create(user=self.agent_user)
        self.assertFalse(agent_profile.has_complete_agent_profile)
        
        # Agent with all required fields should return True
        agent_profile.license_number = '12345'
        agent_profile.phone = '1234567890'
        agent_profile.bio = 'Test bio'
        agent_profile.save()
        self.assertTrue(agent_profile.has_complete_agent_profile)
    
    def test_get_specialties_list(self):
        """Test get_specialties_list method"""
        profile = Profile.objects.create(user=self.user)
        
        # Empty specialties
        self.assertEqual(profile.get_specialties_list(), [])
        
        # Single specialty
        profile.specialties = 'Residential'
        profile.save()
        self.assertEqual(profile.get_specialties_list(), ['Residential'])
        
        # Multiple specialties
        profile.specialties = 'Residential, Commercial, Luxury'
        profile.save()
        self.assertEqual(profile.get_specialties_list(), ['Residential', 'Commercial', 'Luxury'])
    
    def test_get_languages_list(self):
        """Test get_languages_list method"""
        profile = Profile.objects.create(user=self.user)
        
        # Empty languages
        self.assertEqual(profile.get_languages_list(), [])
        
        # Single language
        profile.languages = 'English'
        profile.save()
        self.assertEqual(profile.get_languages_list(), ['English'])
        
        # Multiple languages
        profile.languages = 'English, Spanish, French'
        profile.save()
        self.assertEqual(profile.get_languages_list(), ['English', 'Spanish', 'French'])


class TestAccountViews(TestCase):
    """Test the accounts app views"""
    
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
    
    def test_register_view_get(self):
        """Test registration view GET request"""
        url = reverse('accounts:register')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_register_view_post_valid(self):
        """Test registration view POST with valid data"""
        url = reverse('accounts:register')
        data = {
            'email': 'newuser@example.com',
            'username': 'newuser',
            'password1': 'strongpass123',
            'password2': 'strongpass123',
            'first_name': 'John',
            'last_name': 'Doe'
        }
        response = self.client.post(url, data)
        
        # Check if user was created
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())
        
        # Check if profile was created
        user = User.objects.get(email='newuser@example.com')
        self.assertTrue(hasattr(user, 'profile'))
    
    def test_login_view_get(self):
        """Test login view GET request"""
        url = reverse('accounts:login')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_login_view_post_valid(self):
        """Test login view POST with valid credentials"""
        url = reverse('accounts:login')
        data = {
            'username': self.user.email,
            'password': 'testpass123'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
    
    def test_logout_view(self):
        """Test logout view"""
        self.client.login(username=self.user.email, password='testpass123')
        url = reverse('accounts:logout')
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
    
    def test_profile_view_get(self):
        """Test profile view GET request"""
        self.client.login(username=self.user.email, password='testpass123')
        Profile.objects.create(user=self.user)
        
        url = reverse('accounts:profile')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
    
    def test_profile_view_post(self):
        """Test profile view POST request"""
        self.client.login(username=self.user.email, password='testpass123')
        profile = Profile.objects.create(user=self.user)
        
        url = reverse('accounts:profile')
        data = {
            'bio': 'Updated bio',
            'location': 'New City',
            'website': 'https://newwebsite.com'
        }
        response = self.client.post(url, data)
        
        profile.refresh_from_db()
        self.assertEqual(profile.bio, 'Updated bio')
        self.assertEqual(profile.location, 'New City')
        self.assertEqual(profile.website, 'https://newwebsite.com')

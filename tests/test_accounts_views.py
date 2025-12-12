from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.urls import reverse
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages.middleware import MessageMiddleware
from django.http import HttpRequest
from unittest.mock import patch, MagicMock
import json

from apps.accounts.models import Profile
from apps.accounts.views import (
    CustomLoginView, CustomLogoutView, SignUpView,
    update_notification_settings, delete_account
)

User = get_user_model()


class AccountsViewsTests(TestCase):
    """Test cases for accounts views"""

    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        self.profile = Profile.objects.create(user=self.user)

    def test_custom_login_view_remember_me_checked(self):
        """Test login with remember me checkbox checked"""
        response = self.client.post(reverse('accounts:login'), {
            'username': 'testuser',
            'password': 'testpass123',
            'remember_me': 'on'
        })
        
        # Check that session expiry is set to 2 weeks
        self.assertEqual(self.client.session.get_expiry_age(), 1209600)

    def test_custom_login_view_account_reactivated_message(self):
        """Test login shows reactivation message when account was reactivated"""
        # Set session flag for reactivated account
        session = self.client.session
        session['account_reactivated'] = True
        session.save()
        
        response = self.client.post(reverse('accounts:login'), {
            'username': 'testuser',
            'password': 'testpass123'
        })
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('Your account has been reactivated', str(messages[0]))

    def test_custom_login_view_success_url_with_next(self):
        """Test login redirects to next URL when provided"""
        next_url = reverse('accounts:profile')
        response = self.client.post(
            f'{reverse("accounts:login")}?next={next_url}',
            {
                'username': 'testuser',
                'password': 'testpass123'
            }
        )
        
        self.assertRedirects(response, next_url)

    @override_settings(DEBUG=True)
    def test_signup_view_creates_agent_account(self):
        """Test sign up creates agent account when account_type is agent"""
        response = self.client.post(reverse('accounts:register'), {
            'email': 'agent@example.com',
            'username': 'agent@example.com',  # Form uses email as username
            'first_name': 'Agent',
            'last_name': 'User',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
            'account_type': 'agent'
        })
        
        new_user = User.objects.get(email='agent@example.com')
        self.assertTrue(new_user.is_agent)
        # With DEBUG=True, user should be active
        self.assertTrue(new_user.is_active)

    @override_settings(DEBUG=True)
    def test_signup_view_creates_regular_user_account(self):
        """Test sign up creates regular user account when account_type is user"""
        response = self.client.post(reverse('accounts:register'), {
            'email': 'user@example.com',
            'username': 'user@example.com',  # Form uses email as username
            'first_name': 'Regular',
            'last_name': 'User',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
            'account_type': 'user'
        })
        
        new_user = User.objects.get(email='user@example.com')
        self.assertFalse(new_user.is_agent)
        # With DEBUG=True, user should be active
        self.assertTrue(new_user.is_active)

    def test_signup_view_creates_profile(self):
        """Test sign up creates user profile"""
        response = self.client.post(reverse('accounts:register'), {
            'email': 'profile@example.com',
            'username': 'profile@example.com',  # Form uses email as username
            'first_name': 'Profile',
            'last_name': 'User',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
            'account_type': 'user'
        })
        
        new_user = User.objects.get(email='profile@example.com')
        self.assertTrue(Profile.objects.filter(user=new_user).exists())

    @patch('apps.accounts.views.settings')
    def test_signup_view_production_mode(self, mock_settings):
        """Test sign up in production mode requires email verification"""
        mock_settings.DEBUG = False
        
        with patch.object(SignUpView, 'send_verification_email') as mock_send:
            view = SignUpView()
            view.request = self.client.request()
            
            response = self.client.post(reverse('accounts:register'), {
                'email': 'prod@example.com',
                'username': 'prod@example.com',  # Form uses email as username
                'first_name': 'Production',
                'last_name': 'User',
                'password1': 'ComplexPass123!',
                'password2': 'ComplexPass123!',
                'account_type': 'user'
            })
            
            # Check that user was created but is inactive
            new_user = User.objects.get(email='prod@example.com')
            self.assertFalse(new_user.is_active)
            
            # Check that verification message was shown
            messages = list(get_messages(response.wsgi_request))
            self.assertIn('check your email to verify', str(messages[0]))

    def test_logout_view_adds_message(self):
        """Test logout adds success message"""
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.post(reverse('accounts:logout'))
        
        messages = list(get_messages(response.wsgi_request))
        self.assertEqual(len(messages), 1)
        self.assertIn('logged out successfully', str(messages[0]))

    @patch('apps.accounts.views.settings')
    def test_password_reset_debug_mode(self, mock_settings):
        """Test password reset in DEBUG mode shows reset URL"""
        mock_settings.DEBUG = True
        
        response = self.client.post(reverse('accounts:password_reset'), {
            'email': 'test@example.com'
        })
        
        self.assertIn('debug_reset_url', self.client.session)
        messages = list(get_messages(response.wsgi_request))
        self.assertIn('DEBUG MODE: Reset link generated', str(messages[0]))

    @patch('apps.accounts.views.settings')
    def test_password_reset_debug_mode_invalid_email(self, mock_settings):
        """Test password reset in DEBUG mode with invalid email"""
        mock_settings.DEBUG = True
        
        response = self.client.post(reverse('accounts:password_reset'), {
            'email': 'nonexistent@example.com'
        })
        
        messages = list(get_messages(response.wsgi_request))
        self.assertIn('No account found', str(messages[0]))

    def test_update_notification_settings_success(self):
        """Test AJAX update notification settings succeeds"""
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.post(
            reverse('accounts:update_notifications'),
            data=json.dumps({
                'email_notifications': False,
                'push_notifications': True,
                'message_popup_notifications': False
            }),
            content_type='application/json'
        )
        
        # Debug: print response content if it fails
        if response.status_code != 200:
            print(f"Response status: {response.status_code}")
            print(f"Response content: {response.content}")
        
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        
        # Verify settings were updated
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.email_notifications)
        self.assertTrue(self.profile.push_notifications)
        self.assertFalse(self.profile.message_popup_notifications)

    def test_update_notification_settings_invalid_json(self):
        """Test AJAX update notification settings with invalid JSON"""
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.post(
            reverse('accounts:update_notifications'),
            data='invalid json',
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data['success'])

    def test_delete_account_success(self):
        """Test delete account with correct password"""
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.post(reverse('accounts:delete_account'), {
            'password': 'testpass123'
        })
        
        # Check user is redirected and account is deleted
        self.assertRedirects(response, reverse('listings:index'))
        self.assertFalse(User.objects.filter(username='testuser').exists())

    def test_delete_account_wrong_password(self):
        """Test delete account with wrong password"""
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.post(reverse('accounts:delete_account'), {
            'password': 'wrongpassword'
        })
        
        messages = list(get_messages(response.wsgi_request))
        self.assertIn('Incorrect password', str(messages[0]))
        self.assertTrue(User.objects.filter(username='testuser').exists())

    def test_delete_account_no_password(self):
        """Test delete account without password"""
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.post(reverse('accounts:delete_account'), {})
        
        messages = list(get_messages(response.wsgi_request))
        self.assertIn('Password is required', str(messages[0]))
        self.assertTrue(User.objects.filter(username='testuser').exists())

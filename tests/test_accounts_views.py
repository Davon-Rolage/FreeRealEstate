from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.core import mail
from django.urls import reverse
from unittest.mock import patch
import json

from allauth.account.models import EmailAddress

from apps.accounts.models import Profile
from apps.accounts.views import update_notification_settings, delete_account

User = get_user_model()


class AccountsViewsTests(TestCase):
    """Test cases for accounts views with allauth integration"""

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
        # Create a verified email address so allauth login works
        EmailAddress.objects.create(
            user=self.user,
            email=self.user.email,
            primary=True,
            verified=True
        )

    def test_allauth_login_remember_me_checked(self):
        """Test login with remember me checkbox checked"""
        response = self.client.post(reverse('account_login'), {
            'login': 'testuser',
            'password': 'testpass123',
            'remember': 'on'
        })

        # Check that session expiry is set to 2 weeks
        self.assertEqual(self.client.session.get_expiry_age(), 1209600)

    def test_allauth_login_success_url_with_next(self):
        """Test login redirects to next URL when provided"""
        next_url = reverse('accounts:profile')
        response = self.client.post(
            f'{reverse("account_login")}?next={next_url}',
            {
                'login': 'testuser',
                'password': 'testpass123'
            }
        )

        self.assertRedirects(response, next_url)

    def test_allauth_signup_creates_inactive_property_seeker_account(self):
        """Test sign up creates inactive property seeker account by default"""
        response = self.client.post(reverse('account_signup'), {
            'email': 'user@example.com',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
        })

        new_user = User.objects.get(email='user@example.com')
        self.assertFalse(new_user.is_agent)
        # User should be inactive until email verification
        self.assertFalse(new_user.is_active)

    def test_allauth_signup_creates_profile(self):
        """Test sign up creates user profile"""
        response = self.client.post(reverse('account_signup'), {
            'email': 'profile@example.com',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
        })

        new_user = User.objects.get(email='profile@example.com')
        self.assertTrue(Profile.objects.filter(user=new_user).exists())

    def test_allauth_signup_sends_confirmation_email(self):
        """Test sign up creates an inactive user, sends a confirmation email and
        redirects to the dashboard (ACCOUNT_EMAIL_VERIFICATION is 'optional';
        the custom account adapter keeps new signups inactive until they confirm)."""
        response = self.client.post(reverse('account_signup'), {
            'email': 'prod@example.com',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
        })

        # User is created but kept inactive by the custom adapter until confirmation
        new_user = User.objects.get(email='prod@example.com')
        self.assertFalse(new_user.is_active)

        # A confirmation email is sent
        self.assertEqual(len(mail.outbox), 1)

        # Allauth redirects to the dashboard (which then bounces the inactive
        # user to login — assert the Location header only)
        self.assertRedirects(response, reverse('accounts:dashboard'), fetch_redirect_response=False)

    def test_allauth_logout_view(self):
        """Test logout via allauth"""
        self.client.login(username='testuser', password='testpass123')

        response = self.client.post(reverse('account_logout'))

        self.assertEqual(response.status_code, 302)

    @patch('apps.accounts.forms.settings')
    def test_password_reset_debug_mode(self, mock_settings):
        """Test password reset in DEBUG mode shows reset URL"""
        mock_settings.DEBUG = True

        response = self.client.post(reverse('account_reset_password'), {
            'email': 'test@example.com'
        })

        self.assertIn('debug_reset_url', self.client.session)
        messages_list = list(get_messages(response.wsgi_request))
        self.assertTrue(any('DEBUG MODE: Reset link generated' in str(m) for m in messages_list))

    @patch('apps.accounts.forms.settings')
    def test_password_reset_debug_mode_invalid_email(self, mock_settings):
        """Test password reset in DEBUG mode with invalid email"""
        mock_settings.DEBUG = True

        response = self.client.post(reverse('account_reset_password'), {
            'email': 'nonexistent@example.com'
        })

        messages_list = list(get_messages(response.wsgi_request))
        self.assertTrue(any('No account found' in str(m) for m in messages_list))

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

        messages_list = list(get_messages(response.wsgi_request))
        self.assertIn('Incorrect password', str(messages_list[0]))
        self.assertTrue(User.objects.filter(username='testuser').exists())

    def test_delete_account_no_password(self):
        """Test delete account without password"""
        self.client.login(username='testuser', password='testpass123')

        response = self.client.post(reverse('accounts:delete_account'), {})

        messages_list = list(get_messages(response.wsgi_request))
        self.assertIn('Password is required', str(messages_list[0]))
        self.assertTrue(User.objects.filter(username='testuser').exists())

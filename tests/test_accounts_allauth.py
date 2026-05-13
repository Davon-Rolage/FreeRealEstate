"""
Tests for django-allauth integration:
- Social account adapter account merging
- Email signup creates allauth EmailAddress record
- Profile creation on social signup
- Account adapter sets is_active=False
- Email confirmation signal activates user
"""
from django.test import TestCase, RequestFactory, override_settings, Client
from django.contrib.auth import get_user_model
from django.contrib.sessions.middleware import SessionMiddleware
from django.contrib.messages.middleware import MessageMiddleware
from unittest.mock import MagicMock, patch

from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialLogin

from apps.accounts.adapter import AccountAdapter, SocialAccountAdapter
from apps.accounts.models import Profile
from apps.accounts.signals import activate_user_on_email_confirmation

User = get_user_model()


class AccountAdapterTests(TestCase):
    """Test the custom account adapter"""

    def setUp(self):
        self.adapter = AccountAdapter()
        self.factory = RequestFactory()

    def test_save_user_sets_property_seeker_by_default(self):
        """Test that account adapter sets is_agent=False for all new users"""
        request = self.factory.post('/accounts/signup/')

        user = User(
            username='testuser',
            email='user@example.com',
        )
        user.set_password('testpass123')
        user.save()

        form = MagicMock()
        form.cleaned_data = {
            'email': 'user@example.com',
            'username': 'testuser',
        }

        saved_user = self.adapter.save_user(request, user, form, commit=True)

        self.assertFalse(saved_user.is_agent)
        self.assertTrue(Profile.objects.filter(user=saved_user).exists())

    def test_save_user_sets_inactive_by_default(self):
        """Test that account adapter sets is_active=False for new users"""
        request = self.factory.post('/accounts/signup/')

        user = User(
            username='inactiveuser',
            email='inactive@example.com',
        )
        user.set_password('testpass123')
        user.save()

        form = MagicMock()
        form.cleaned_data = {
            'email': 'inactive@example.com',
            'username': 'inactiveuser',
        }

        saved_user = self.adapter.save_user(request, user, form, commit=True)
        self.assertFalse(saved_user.is_active)

    def test_get_login_redirect_url_with_next(self):
        """Test that login redirect respects ?next= parameter"""
        request = self.factory.get('/accounts/login/?next=/dashboard/')
        url = self.adapter.get_login_redirect_url(request)
        self.assertEqual(url, '/dashboard/')

    def test_get_login_redirect_url_default(self):
        """Test that login redirect falls back to settings"""
        request = self.factory.get('/accounts/login/')
        url = self.adapter.get_login_redirect_url(request)
        self.assertEqual(url, '/properties/')

    def test_get_email_verification_redirect_url(self):
        """Test email verification redirect goes to dashboard"""
        request = self.factory.get('/')
        self.adapter.request = request
        # Mock authenticated user
        user = MagicMock()
        user.is_authenticated = True
        self.adapter.request.user = user

        email_address = MagicMock()
        url = self.adapter.get_email_verification_redirect_url(email_address)
        self.assertEqual(url, '/accounts/dashboard/')


class SocialAccountAdapterTests(TestCase):
    """Test the custom social account adapter"""

    def setUp(self):
        self.adapter = SocialAccountAdapter()
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='existinguser',
            email='existing@example.com',
            password='testpass123'
        )
        Profile.objects.create(user=self.user)

    def _add_session_to_request(self, request):
        middleware = SessionMiddleware(lambda x: None)
        middleware.process_request(request)
        request.session.save()

    def test_pre_social_login_merges_by_email(self):
        """Test that social login merges with existing user by email"""
        request = self.factory.get('/accounts/google/login/callback/')
        self._add_session_to_request(request)

        account = SocialAccount(
            provider='google',
            uid='12345',
            extra_data={'email': 'existing@example.com'}
        )
        sociallogin = SocialLogin(
            user=User(email='existing@example.com'),
            account=account,
        )

        self.assertFalse(sociallogin.is_existing)

        self.adapter.pre_social_login(request, sociallogin)

        self.assertTrue(sociallogin.is_existing)
        self.assertEqual(sociallogin.user, self.user)

    def test_pre_social_login_no_merge_for_new_email(self):
        """Test that social login does not merge when email is new"""
        request = self.factory.get('/accounts/google/login/callback/')
        self._add_session_to_request(request)

        account = SocialAccount(
            provider='google',
            uid='67890',
            extra_data={'email': 'newuser@example.com'}
        )
        new_user = User(email='newuser@example.com', username='newuser')
        sociallogin = SocialLogin(user=new_user, account=account)

        self.adapter.pre_social_login(request, sociallogin)

        self.assertFalse(sociallogin.is_existing)

    def test_pre_social_login_ignores_existing(self):
        """Test that pre_social_login does nothing if already existing"""
        request = self.factory.get('/accounts/google/login/callback/')
        self._add_session_to_request(request)

        social_account = SocialAccount.objects.create(
            user=self.user,
            provider='google',
            uid='12345'
        )
        sociallogin = SocialLogin(
            user=self.user,
            account=social_account,
        )
        self.assertTrue(sociallogin.is_existing)

        self.adapter.pre_social_login(request, sociallogin)
        self.assertTrue(sociallogin.is_existing)

    def test_save_user_creates_profile(self):
        """Test that social signup creates a Profile"""
        request = self.factory.get('/accounts/google/login/callback/')
        self._add_session_to_request(request)

        new_user = User.objects.create_user(
            username='socialuser',
            email='social@example.com',
            password='testpass123'
        )
        account = SocialAccount(
            provider='google',
            uid='social123',
            user=new_user,
        )
        sociallogin = SocialLogin(user=new_user, account=account)

        self.adapter.save_user(request, sociallogin, form=None)

        self.assertTrue(Profile.objects.filter(user=new_user).exists())

    def test_populate_user_falls_back_to_email_prefix_for_username(self):
        """Test populate_user uses email prefix when username is empty"""
        request = self.factory.get('/')
        sociallogin = MagicMock()

        user = self.adapter.populate_user(
            request,
            sociallogin,
            {'email': 'testuser@example.com'}
        )

        self.assertEqual(user.username, 'testuser')


class SignUpViewAllauthIntegrationTests(TestCase):
    """Test that our custom signup creates allauth EmailAddress records"""

    def setUp(self):
        self.client = self.client_class()

    def test_signup_creates_unverified_email_address(self):
        """Test that signup creates an unverified allauth EmailAddress"""
        response = self.client.post('/accounts/signup/', {
            'email': 'new@example.com',
            'password1': 'ComplexPass123!',
            'password2': 'ComplexPass123!',
        })

        user = User.objects.get(email='new@example.com')
        email_address = EmailAddress.objects.get(user=user, email='new@example.com')
        self.assertFalse(email_address.verified)


class EmailConfirmedSignalTests(TestCase):
    """Test the email_confirmed signal handler activates inactive users"""

    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username='inactive',
            email='inactive@example.com',
            password='testpass123',
            is_active=False
        )
        Profile.objects.create(user=self.user)
        self.email_address = EmailAddress.objects.create(
            user=self.user,
            email='inactive@example.com',
            primary=True,
            verified=False
        )

    def _add_session_and_messages_to_request(self, request):
        session_middleware = SessionMiddleware(lambda x: None)
        session_middleware.process_request(request)
        request.session.save()
        message_middleware = MessageMiddleware(lambda x: None)
        message_middleware.process_request(request)

    def test_activate_user_on_email_confirmation(self):
        """Test that email confirmation activates an inactive user"""
        request = self.factory.get('/accounts/confirm-email/test-key/')
        self._add_session_and_messages_to_request(request)

        self.assertFalse(self.user.is_active)

        activate_user_on_email_confirmation(
            sender=None,
            request=request,
            email_address=self.email_address
        )

        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)

    def test_signal_does_nothing_for_already_active_user(self):
        """Test that signal does nothing if user is already active"""
        self.user.is_active = True
        self.user.save()

        request = self.factory.get('/accounts/confirm-email/test-key/')
        self._add_session_and_messages_to_request(request)

        activate_user_on_email_confirmation(
            sender=None,
            request=request,
            email_address=self.email_address
        )

        self.user.refresh_from_db()
        self.assertTrue(self.user.is_active)

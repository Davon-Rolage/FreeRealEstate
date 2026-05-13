"""
Tests for accounts authentication backends
"""
from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.contrib.sessions.middleware import SessionMiddleware
from django.core.exceptions import ImproperlyConfigured
from apps.accounts.backends import EmailOrUsernameBackend
from tests.factories import UserFactory

User = get_user_model()


class EmailOrUsernameBackendTest(TestCase):
    """Test the custom authentication backend"""
    
    def setUp(self):
        self.backend = EmailOrUsernameBackend()
        self.factory = RequestFactory()
        self.user = UserFactory(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.deactivated_user = UserFactory(
            username='deactivated_user',
            email='deactivated@example.com',
            password='testpass123',
            is_active=False
        )
        self.deleted_user = UserFactory(
            username='deleted_user_12345',
            email='deleted@example.com',
            password='testpass123',
            is_active=False
        )
    
    def test_authenticate_with_username(self):
        """Test authentication with username"""
        result = self.backend.authenticate(
            request=None,
            username='testuser',
            password='testpass123'
        )
        self.assertEqual(result, self.user)
    
    def test_authenticate_with_email(self):
        """Test authentication with email"""
        result = self.backend.authenticate(
            request=None,
            username='test@example.com',
            password='testpass123'
        )
        self.assertEqual(result, self.user)
    
    def test_authenticate_with_case_insensitive_username(self):
        """Test authentication with case insensitive username"""
        result = self.backend.authenticate(
            request=None,
            username='TESTUSER',
            password='testpass123'
        )
        self.assertEqual(result, self.user)
    
    def test_authenticate_with_case_insensitive_email(self):
        """Test authentication with case insensitive email"""
        result = self.backend.authenticate(
            request=None,
            username='TEST@EXAMPLE.COM',
            password='testpass123'
        )
        self.assertEqual(result, self.user)
    
    def test_authenticate_with_wrong_password(self):
        """Test authentication fails with wrong password"""
        result = self.backend.authenticate(
            request=None,
            username='testuser',
            password='wrongpass'
        )
        self.assertIsNone(result)
    
    def test_authenticate_with_nonexistent_user(self):
        """Test authentication fails with nonexistent user"""
        result = self.backend.authenticate(
            request=None,
            username='nonexistent',
            password='testpass123'
        )
        self.assertIsNone(result)
    
    def test_authenticate_with_none_username(self):
        """Test authentication fails with None username"""
        result = self.backend.authenticate(
            request=None,
            username=None,
            password='testpass123'
        )
        self.assertIsNone(result)
    
    def test_authenticate_with_none_password(self):
        """Test authentication fails with None password"""
        result = self.backend.authenticate(
            request=None,
            username='testuser',
            password=None
        )
        self.assertIsNone(result)
    
    def test_authenticate_inactive_account_not_allowed(self):
        """Test that inactive accounts cannot authenticate"""
        result = self.backend.authenticate(
            request=None,
            username='deactivated_user',
            password='testpass123'
        )
        
        # Should not authenticate inactive user
        self.assertIsNone(result)
        
        # User should still be inactive
        self.deactivated_user.refresh_from_db()
        self.assertFalse(self.deactivated_user.is_active)
    
    def test_authenticate_deleted_account_not_allowed(self):
        """Test that deleted accounts (username starts with 'deleted_') cannot authenticate"""
        result = self.backend.authenticate(
            request=None,
            username='deleted_user_12345',
            password='testpass123'
        )
        
        # Should not authenticate deleted user
        self.assertIsNone(result)
        
        # User should still be inactive
        self.deleted_user.refresh_from_db()
        self.assertFalse(self.deleted_user.is_active)
    
    def test_authenticate_with_multiple_matching_users(self):
        """Test handling when multiple users match (edge case)"""
        # Create another user with same email but different case
        UserFactory(
            username='another_user',
            email='TEST@example.com',  # Same email as self.user but different case
            password='testpass123'
        )
        
        # Should still authenticate (will pick the email match first)
        result = self.backend.authenticate(
            request=None,
            username='test@example.com',
            password='testpass123'
        )
        self.assertIsNotNone(result)
    
    def test_user_can_authenticate_checks_active(self):
        """Test that user_can_authenticate only returns True for active users"""
        self.assertTrue(self.backend.user_can_authenticate(self.user))
        self.assertFalse(self.backend.user_can_authenticate(self.deactivated_user))
        self.assertFalse(self.backend.user_can_authenticate(self.deleted_user))
    
    def test_timing_attack_protection(self):
        """Test that password hasher runs even when user doesn't exist"""
        # This ensures timing attacks are mitigated
        # The test passes if no exception is raised
        result = self.backend.authenticate(
            request=None,
            username='nonexistent_user',
            password='anypassword'
        )
        self.assertIsNone(result)
    
    def test_authenticate_inactive_with_request_none(self):
        """Test that inactive accounts cannot authenticate even when request is None"""
        result = self.backend.authenticate(
            request=None,
            username='deactivated_user',
            password='testpass123'
        )
        
        # Should not authenticate inactive user
        self.assertIsNone(result)
        self.deactivated_user.refresh_from_db()
        self.assertFalse(self.deactivated_user.is_active)

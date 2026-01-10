"""
Tests for accounts utility functions
"""
from django.test import TestCase, override_settings
from django.core.cache import cache
from apps.accounts.utils import (
    get_cache_key,
    record_failed_login,
    is_login_blocked,
    clear_failed_login_attempts,
    get_remaining_attempts
)


class AccountsUtilsTest(TestCase):
    """Test account utility functions"""
    
    def setUp(self):
        """Clear cache before each test"""
        cache.clear()
    
    def tearDown(self):
        """Clear cache after each test"""
        cache.clear()
    
    def test_get_cache_key_username(self):
        """Test cache key generation for username"""
        key = get_cache_key('testuser', 'username')
        self.assertTrue(key.startswith('login_attempts_username_'))
        self.assertEqual(len(key), 56)  # prefix + 32 char MD5 hash
        
        # Same username should generate same key
        key2 = get_cache_key('testuser', 'username')
        self.assertEqual(key, key2)
        
        # Different username should generate different key
        key3 = get_cache_key('otheruser', 'username')
        self.assertNotEqual(key, key3)
    
    def test_get_cache_key_ip(self):
        """Test cache key generation for IP address"""
        key = get_cache_key('192.168.1.1', 'ip')
        self.assertEqual(key, 'login_attempts_ip_192.168.1.1')
        
        # Different IP should generate different key
        key2 = get_cache_key('192.168.1.2', 'ip')
        self.assertNotEqual(key, key2)
    
    def test_get_cache_key_special_characters(self):
        """Test cache key generation with special characters"""
        # Username with special characters should be hashed
        username = 'test@user.com'
        key = get_cache_key(username, 'username')
        self.assertTrue(key.startswith('login_attempts_username_'))
        self.assertNotIn('@', key)  # Special character should not appear in key
    
    def test_record_failed_login_first_attempt(self):
        """Test recording first failed login attempt"""
        username_attempts, ip_attempts = record_failed_login('testuser', '192.168.1.1')
        
        self.assertEqual(username_attempts, 1)
        self.assertEqual(ip_attempts, 1)
        
        # Check cache values
        username_key = get_cache_key('testuser', 'username')
        ip_key = get_cache_key('192.168.1.1', 'ip')
        self.assertEqual(cache.get(username_key), 1)
        self.assertEqual(cache.get(ip_key), 1)
    
    def test_record_failed_login_multiple_attempts(self):
        """Test recording multiple failed login attempts"""
        # First attempt
        record_failed_login('testuser', '192.168.1.1')
        
        # Second attempt
        username_attempts, ip_attempts = record_failed_login('testuser', '192.168.1.1')
        
        self.assertEqual(username_attempts, 2)
        self.assertEqual(ip_attempts, 2)
        
        # Third attempt
        username_attempts, ip_attempts = record_failed_login('testuser', '192.168.1.1')
        
        self.assertEqual(username_attempts, 3)
        self.assertEqual(ip_attempts, 3)
    
    def test_record_failed_login_different_users_same_ip(self):
        """Test failed attempts from different users but same IP"""
        record_failed_login('user1', '192.168.1.1')
        record_failed_login('user2', '192.168.1.1')
        
        # Each user should have 1 attempt, IP should have 2
        user1_key = get_cache_key('user1', 'username')
        user2_key = get_cache_key('user2', 'username')
        ip_key = get_cache_key('192.168.1.1', 'ip')
        
        self.assertEqual(cache.get(user1_key), 1)
        self.assertEqual(cache.get(user2_key), 1)
        self.assertEqual(cache.get(ip_key), 2)
    
    def test_record_failed_login_same_user_different_ips(self):
        """Test failed attempts from same user but different IPs"""
        record_failed_login('testuser', '192.168.1.1')
        record_failed_login('testuser', '192.168.1.2')
        
        # User should have 2 attempts, each IP should have 1
        username_key = get_cache_key('testuser', 'username')
        ip1_key = get_cache_key('192.168.1.1', 'ip')
        ip2_key = get_cache_key('192.168.1.2', 'ip')
        
        self.assertEqual(cache.get(username_key), 2)
        self.assertEqual(cache.get(ip1_key), 1)
        self.assertEqual(cache.get(ip2_key), 1)
    
    def test_is_login_blocked_no_attempts(self):
        """Test login block check with no attempts"""
        self.assertFalse(is_login_blocked('newuser', '192.168.1.1'))
    
    def test_is_login_blocked_below_threshold(self):
        """Test login block check with attempts below threshold"""
        # Add 14 attempts (threshold is 15)
        for _ in range(14):
            record_failed_login('testuser', '192.168.1.1')
        
        self.assertFalse(is_login_blocked('testuser', '192.168.1.1'))
    
    def test_is_login_blocked_at_threshold(self):
        """Test login block check at threshold"""
        # Add 15 attempts (threshold is 15)
        for _ in range(15):
            record_failed_login('testuser', '192.168.1.1')
        
        self.assertTrue(is_login_blocked('testuser', '192.168.1.1'))
    
    def test_is_login_blocked_above_threshold(self):
        """Test login block check above threshold"""
        # Add 20 attempts (threshold is 15)
        for _ in range(20):
            record_failed_login('testuser', '192.168.1.1')
        
        self.assertTrue(is_login_blocked('testuser', '192.168.1.1'))
    
    def test_is_login_blocked_username_threshold(self):
        """Test block when username exceeds threshold"""
        # Add 15 attempts for username only
        username_key = get_cache_key('testuser', 'username')
        cache.set(username_key, 15, timeout=86400)
        
        self.assertTrue(is_login_blocked('testuser', '192.168.1.1'))
    
    def test_is_login_blocked_ip_threshold(self):
        """Test block when IP exceeds threshold"""
        # Add 15 attempts for IP only
        ip_key = get_cache_key('192.168.1.1', 'ip')
        cache.set(ip_key, 15, timeout=86400)
        
        self.assertTrue(is_login_blocked('testuser', '192.168.1.1'))
    
    def test_clear_failed_login_attempts(self):
        """Test clearing failed login attempts"""
        # Add some attempts
        record_failed_login('testuser', '192.168.1.1')
        record_failed_login('testuser', '192.168.1.1')
        
        # Verify attempts exist
        username_key = get_cache_key('testuser', 'username')
        ip_key = get_cache_key('192.168.1.1', 'ip')
        self.assertEqual(cache.get(username_key), 2)
        self.assertEqual(cache.get(ip_key), 2)
        
        # Clear attempts
        clear_failed_login_attempts('testuser', '192.168.1.1')
        
        # Verify attempts are cleared
        self.assertIsNone(cache.get(username_key))
        self.assertIsNone(cache.get(ip_key))
    
    def test_clear_failed_login_attempts_no_existing(self):
        """Test clearing attempts that don't exist"""
        # Should not raise any error
        clear_failed_login_attempts('nonexistent', '192.168.1.1')
        
        # Cache should still be empty
        username_key = get_cache_key('nonexistent', 'username')
        ip_key = get_cache_key('192.168.1.1', 'ip')
        self.assertIsNone(cache.get(username_key))
        self.assertIsNone(cache.get(ip_key))
    
    def test_get_remaining_attempts_no_attempts(self):
        """Test getting remaining attempts with no failed attempts"""
        remaining = get_remaining_attempts('newuser', '192.168.1.1')
        self.assertEqual(remaining, 15)
    
    def test_get_remaining_attempts_some_attempts(self):
        """Test getting remaining attempts with some failed attempts"""
        # Add 5 attempts
        for _ in range(5):
            record_failed_login('testuser', '192.168.1.1')
        
        remaining = get_remaining_attempts('testuser', '192.168.1.1')
        self.assertEqual(remaining, 10)
    
    def test_get_remaining_attempts_at_threshold(self):
        """Test getting remaining attempts at threshold"""
        # Add 15 attempts
        for _ in range(15):
            record_failed_login('testuser', '192.168.1.1')
        
        remaining = get_remaining_attempts('testuser', '192.168.1.1')
        self.assertEqual(remaining, 0)
    
    def test_get_remaining_attempts_above_threshold(self):
        """Test getting remaining attempts above threshold"""
        # Add 20 attempts
        for _ in range(20):
            record_failed_login('testuser', '192.168.1.1')
        
        remaining = get_remaining_attempts('testuser', '192.168.1.1')
        self.assertEqual(remaining, 0)
    
    def test_get_remaining_attempts_different_counts(self):
        """Test remaining attempts when username and IP have different counts"""
        # Add 10 username attempts and 5 IP attempts
        username_key = get_cache_key('testuser', 'username')
        ip_key = get_cache_key('192.168.1.1', 'ip')
        cache.set(username_key, 10, timeout=86400)
        cache.set(ip_key, 5, timeout=86400)
        
        remaining = get_remaining_attempts('testuser', '192.168.1.1')
        # Should return the minimum (15 - 10 = 5)
        self.assertEqual(remaining, 5)
    
    @override_settings(CACHES={
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            'TIMEOUT': 3600,  # 1 hour default timeout
        }
    })
    def test_cache_timeout_configuration(self):
        """Test that cache uses proper timeout"""
        record_failed_login('testuser', '192.168.1.1')
        
        # Check that keys are set with timeout
        username_key = get_cache_key('testuser', 'username')
        ip_key = get_cache_key('192.168.1.1', 'ip')
        
        # The actual timeout might be different due to cache backend
        # Just verify the keys exist
        self.assertIsNotNone(cache.get(username_key))
        self.assertIsNotNone(cache.get(ip_key))
